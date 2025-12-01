from rest_framework import viewsets, permissions, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Avg, Count
from .models import Genre, Series, SeriesGenre, Chapter, SeriesRating, SeriesView, ChapterView
from .serializers import (
    GenreSerializer, SeriesSerializer, SeriesDetailSerializer,
    SeriesGenreSerializer, ChapterSerializer, ChapterListSerializer, SeriesRatingSerializer,
    SeriesRecentUpdatesSerializer
)
from store.models import UserAdvanceAccess


def get_user_max_advance_chapters(user):
    """Get the maximum number of advance chapters a user has access to."""
    if not user or not user.is_authenticated:
        return 0
    
    try:
        user_access = UserAdvanceAccess.objects.get(user=user)
        return int(user_access.tier)
    except UserAdvanceAccess.DoesNotExist:
        return 0


def is_chapter_advanced(series, chapter_number):
    """Check if a chapter is considered advanced (requires subscription)."""
    total_chapters = series.chapters.count()
    
    # First 100 chapters are always free
    if chapter_number <= 100:
        return False
    
    # If series has 100 or fewer chapters, all are free
    if total_chapters <= 100:
        return False
    
    # Any chapter beyond 100 is advanced
    return True


def can_user_access_chapter(user, series, chapter_number):
    """Check if a user can access a specific chapter."""
    total_chapters = series.chapters.count()
    
    # First 100 chapters are always free
    if chapter_number <= 100:
        return True
    
    # If series has 100 or fewer chapters, all are free
    if total_chapters <= 100:
        return True
    
    # Chapter is beyond 100, so it's advanced
    if not user or not user.is_authenticated:
        return False
    
    max_advance = get_user_max_advance_chapters(user)
    if max_advance == 0:
        return False
    
    # Calculate accessible chapters based on series size
    if total_chapters <= 150:
        # Series 101-150: Advanced chapters = total - 100
        # 116 chapters: 16 advanced, need +5 for ch105, +15 for ch115, +50 for ch116
        accessible_up_to = 100 + max_advance
    else:
        # Series 151+: Last 50 are advanced, free range grows
        # 200 chapters: 150 free, +5 for ch155, +15 for ch165, +50 for ch200
        free_chapter_count = total_chapters - 50
        accessible_up_to = free_chapter_count + max_advance
    
    return chapter_number <= accessible_up_to


class ViewTrackingMixin:
    def _get_client_ip(self, request):
        """Get client IP address from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            # Get the first IP (original client)
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class GenreViewSet(viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing Genre instances.
    """
    queryset = Genre.objects.all()
    pagination_class = None
    serializer_class = GenreSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']

    @action(detail=True, methods=['get'])
    def series(self, request, pk=None):
        """Get all series for this genre"""
        genre = self.get_object()
        series = genre.series.all()
        serializer = SeriesSerializer(series, many=True)
        return Response(serializer.data)


class SeriesViewSet(ViewTrackingMixin, viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing Series instances.
    """
    queryset = Series.objects.all().prefetch_related('genres', 'chapters').annotate(
        avg_rating=Avg('ratings__rating'),
        total_views=Count('series_views__visitor_id', distinct=True) + Count('chapters__chapter_views__visitor_id', distinct=True)
    )
    pagination_class = None
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'genres']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'updated_at', 'title']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Override to support filtering by multiple genre IDs."""
        queryset = super().get_queryset()
        
        # Handle multiple genre filtering via query params
        genre_ids = self.request.query_params.getlist('genre')
        if genre_ids:
            # Filter series that have ALL of the specified genres
            # Use a separate filter for each genre to ensure ALL are present
            # This allows users to find series that match multiple genre criteria simultaneously
            # (e.g., both Fantasy AND Romance), rather than just any one of the selected genres.
            for genre_id in genre_ids:
                queryset = queryset.filter(genres__genre_id=genre_id)
            # .distinct() is required because filtering on the many-to-many 'genres' relationship
            # can cause the same series to appear multiple times
            queryset = queryset.distinct()
        
        return queryset

    def get_permissions(self):
        """
        Allow anonymous access to list and retrieve actions.
        """
        if self.action in ['list', 'retrieve']:
            return [permissions.AllowAny()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return SeriesDetailSerializer
        return SeriesSerializer

    @action(detail=True, methods=['get'])
    def chapters(self, request, pk=None):
        """Get all chapters for this series"""
        series = self.get_object()
        chapters = series.chapters.all().order_by('chapter_number')
        serializer = ChapterListSerializer(chapters, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def recent_updates(self, request):
        """Get recently updated series with their latest accessible chapters."""
        # Get top 20 most recently updated series
        recent_series = Series.objects.all().order_by('-updated_at')[:20]
        serializer = SeriesRecentUpdatesSerializer(recent_series, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_genre(self, request):
        """Filter series by genre name"""
        genre_name = request.query_params.get('genre', None)
        if genre_name:
            series = Series.objects.filter(genres__name__iexact=genre_name)
            serializer = self.get_serializer(series, many=True)
            return Response(serializer.data)
        return Response({'error': 'genre parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def rate(self, request, pk=None):
        """Rate a series (1-5 stars). Requires authentication."""
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Authentication required to rate a series'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        series = self.get_object()
        rating_value = request.data.get('rating')
        
        if not rating_value:
            return Response(
                {'error': 'Rating value is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            rating_value = int(rating_value)
            if rating_value < 1 or rating_value > 5:
                raise ValueError
        except (ValueError, TypeError):
            return Response(
                {'error': 'Rating must be an integer between 1 and 5'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if user has already rated
        existing_rating = SeriesRating.objects.filter(
            series=series,
            user=request.user
        ).first()
        
        if existing_rating:
            return Response(
                {'error': 'You have already rated this series'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create new rating
        rating = SeriesRating.objects.create(
            series=series,
            user=request.user,
            rating=rating_value
        )
        
        serializer = SeriesRatingSerializer(rating)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.AllowAny])
    def track_view(self, request, pk=None):
        """Track a view for this series."""
        series = self.get_object()
        
        # Get visitor ID (user ID if authenticated, otherwise session/IP)
        if request.user.is_authenticated:
            visitor_id = f"user_{request.user.user_id}"
        else:
            # Use session key or IP address as fallback
            visitor_id = request.session.session_key
            if not visitor_id:
                # Create session if it doesn't exist
                request.session.create()
                visitor_id = request.session.session_key
            if not visitor_id:
                # Fallback to IP
                visitor_id = self._get_client_ip(request)
        
        # Create or get view (unique constraint prevents duplicates)
        view, created = SeriesView.objects.get_or_create(
            series=series,
            visitor_id=visitor_id
        )
        
        return Response({
            'message': 'View tracked' if created else 'View already recorded',
            'view_count': series.total_view_count
        }, status=status.HTTP_200_OK)

class SeriesGenreViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Series-Genre relationships.
    """
    queryset = SeriesGenre.objects.all()
    serializer_class = SeriesGenreSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]


class ChapterViewSet(ViewTrackingMixin, viewsets.ModelViewSet):
    """
    ViewSet for viewing and editing Chapter instances.
    """
    queryset = Chapter.objects.all().select_related('series').annotate(
        view_count_annotation=Count('chapter_views', distinct=True)
    )
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['series']
    ordering_fields = ['chapter_number', 'publication_date', 'created_at']
    ordering = ['series', 'chapter_number']

    def get_permissions(self):
        """
        Allow anonymous access to list and retrieve actions.
        """
        if self.action in ['list', 'retrieve']:
            return [permissions.AllowAny()]
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'list':
            return ChapterListSerializer
        return ChapterSerializer
    
    def get_serializer_context(self):
        """Pass request context to serializer."""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    @action(detail=True, methods=['get'])
    def next(self, request, pk=None):
        """Get the next chapter in the series"""
        chapter = self.get_object()
        next_chapter = Chapter.objects.filter(
            series=chapter.series,
            chapter_number=chapter.chapter_number + 1
        ).first()
        if next_chapter:
            serializer = ChapterSerializer(next_chapter)
            return Response(serializer.data)
        return Response({'message': 'No next chapter available'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=['get'])
    def previous(self, request, pk=None):
        """Get the previous chapter in the series"""
        chapter = self.get_object()
        prev_chapter = Chapter.objects.filter(
            series=chapter.series,
            chapter_number=chapter.chapter_number - 1
        ).first()
        if prev_chapter:
            serializer = ChapterSerializer(prev_chapter)
            return Response(serializer.data)
        return Response({'message': 'No previous chapter available'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.AllowAny])
    def track_view(self, request, pk=None):
        """Track a view for this chapter."""
        chapter = self.get_object()
        
        # Get visitor ID (user ID if authenticated, otherwise session/IP)
        if request.user.is_authenticated:
            visitor_id = f"user_{request.user.user_id}"
        else:
            # Use session key or IP address as fallback
            visitor_id = request.session.session_key
            if not visitor_id:
                # Create session if it doesn't exist
                request.session.create()
                visitor_id = request.session.session_key
            if not visitor_id:
                # Fallback to IP
                visitor_id = self._get_client_ip(request)
        
        # Create or get view (unique constraint prevents duplicates)
        view, created = ChapterView.objects.get_or_create(
            chapter=chapter,
            visitor_id=visitor_id
        )
        
        return Response({
            'message': 'View tracked' if created else 'View already recorded',
            'view_count': chapter.view_count
        }, status=status.HTTP_200_OK)
