from rest_framework import serializers
from .models import Genre, Series, SeriesGenre, Chapter, SeriesRating


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ['genre_id', 'name']
        read_only_fields = ['genre_id']


class SeriesGenreSerializer(serializers.ModelSerializer):
    genre_name = serializers.CharField(source='genre.name', read_only=True)
    series_title = serializers.CharField(source='series.title', read_only=True)

    class Meta:
        model = SeriesGenre
        fields = ['series_genre_id', 'series', 'series_title', 'genre', 'genre_name']
        read_only_fields = ['series_genre_id']


class ChapterSerializer(serializers.ModelSerializer):
    series_title = serializers.CharField(source='series.title', read_only=True)
    view_count = serializers.IntegerField(source='view_count_annotation', read_only=True)
    is_advanced = serializers.SerializerMethodField()
    has_access = serializers.SerializerMethodField()

    class Meta:
        model = Chapter
        fields = [
            'chapter_id', 'series', 'series_title', 'chapter_number', 
            'title', 'content', 'word_count', 'publication_date',
            'view_count', 'is_advanced', 'has_access', 'created_at', 'updated_at'
        ]
        read_only_fields = ['chapter_id', 'view_count', 'created_at', 'updated_at']
    
    def get_is_advanced(self, obj):
        """Check if this chapter is advanced (requires subscription)."""
        from .views import is_chapter_advanced
        return is_chapter_advanced(obj.series, obj.chapter_number)
    
    def get_has_access(self, obj):
        """Check if the requesting user has access to this chapter."""
        from .views import can_user_access_chapter
        request = self.context.get('request')
        user = request.user if request else None
        return can_user_access_chapter(user, obj.series, obj.chapter_number)
    
    def to_representation(self, instance):
        """Override to truncate content if user doesn't have access."""
        ret = super().to_representation(instance)
        
        # If user doesn't have access and chapter is advanced, truncate content
        if ret.get('is_advanced') and not ret.get('has_access'):
            content = ret.get('content', '')
            words = content.split()
            if len(words) > 200:
                ret['content'] = ' '.join(words[:200]) + '...'
        
        return ret


class ChapterListSerializer(serializers.ModelSerializer):
    """Serializer for listing chapters without full content"""
    series_title = serializers.CharField(source='series.title', read_only=True)
    view_count = serializers.IntegerField(source='view_count_annotation', read_only=True)
    is_advanced = serializers.SerializerMethodField()
    has_access = serializers.SerializerMethodField()

    class Meta:
        model = Chapter
        fields = [
            'chapter_id', 'series', 'series_title', 'chapter_number', 
            'title', 'word_count', 'publication_date', 'view_count',
            'is_advanced', 'has_access', 'created_at', 'updated_at'
        ]
        read_only_fields = ['chapter_id', 'view_count', 'created_at', 'updated_at']
    
    def get_is_advanced(self, obj):
        """Check if this chapter is advanced (requires subscription)."""
        from .views import is_chapter_advanced
        return is_chapter_advanced(obj.series, obj.chapter_number)
    
    def get_has_access(self, obj):
        """Check if the requesting user has access to this chapter."""
        from .views import can_user_access_chapter
        request = self.context.get('request')
        user = request.user if request else None
        return can_user_access_chapter(user, obj.series, obj.chapter_number)


class SeriesSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    genre_ids = serializers.PrimaryKeyRelatedField(
        many=True, 
        queryset=Genre.objects.all(), 
        source='genres', 
        write_only=True,
        required=False
    )

    class Meta:
        model = Series
        fields = ['series_id', 'title', 'description', 'cover_image_url', 'author', 'status', 
                  'genres', 'genre_ids', 'created_at', 'updated_at']
        read_only_fields = ['series_id', 'created_at', 'updated_at']


class SeriesRecentUpdatesSerializer(serializers.ModelSerializer):
    """Serializer for series with recent accessible chapters."""
    genres = GenreSerializer(many=True, read_only=True)
    recent_chapters = serializers.SerializerMethodField()

    class Meta:
        model = Series
        fields = ['series_id', 'title', 'cover_image_url', 'genres', 'recent_chapters', 'updated_at']

    def get_recent_chapters(self, obj):
        """Get the last 3 accessible chapters for the user."""
        from .views import can_user_access_chapter
        request = self.context.get('request')
        user = request.user if request and request.user.is_authenticated else None
        
        # Fetch last 10 chapters to ensure we find 3 accessible ones
        # (In case the last few are advanced and user has no access)
        chapters = obj.chapters.all().order_by('-chapter_number')[:10]
        
        accessible_chapters = []
        for chapter in chapters:
            if can_user_access_chapter(user, obj, chapter.chapter_number):
                accessible_chapters.append(chapter)
                if len(accessible_chapters) >= 3:
                    break
        
        return ChapterListSerializer(accessible_chapters, many=True, context=self.context).data


class SeriesDetailSerializer(SeriesSerializer):
    """Detailed serializer including chapters list"""
    chapters = ChapterListSerializer(many=True, read_only=True)

    class Meta(SeriesSerializer.Meta):
        fields = SeriesSerializer.Meta.fields + ['chapters']


class SeriesRatingSerializer(serializers.ModelSerializer):
    """Serializer for rating a series."""
    user_username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = SeriesRating
        fields = ['rating_id', 'series', 'user', 'user_username', 'rating', 'created_at', 'updated_at']
        read_only_fields = ['rating_id', 'user', 'created_at', 'updated_at']

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5 stars.")
        return value
