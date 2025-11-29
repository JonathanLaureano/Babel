from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from library.models import Series, Chapter


class Command(BaseCommand):
    help = 'Add 150 test chapters to an existing series'

    def add_arguments(self, parser):
        parser.add_argument(
            '--series-id',
            type=str,
            help='UUID of the series to add chapters to (optional, defaults to first series)'
        )
        parser.add_argument(
            '--count',
            type=int,
            default=150,
            help='Number of chapters to add (default: 150)'
        )

    def handle(self, *args, **options):
        series_id = options.get('series_id')
        count = options['count']
        
        # Get the series
        if series_id:
            try:
                series = Series.objects.get(series_id=series_id)
            except Series.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Series with ID {series_id} not found'))
                return
        else:
            series = Series.objects.first()
            if not series:
                self.stdout.write(self.style.ERROR('No series found in database'))
                return
        
        self.stdout.write(f'Adding {count} chapters to series: {series.title}')
        
        # Get the last chapter number
        last_chapter = series.chapters.order_by('-chapter_number').first()
        start_number = (last_chapter.chapter_number + 1) if last_chapter else 1
        
        # Sample content variations for more realistic test data
        content_templates = [
            "The journey continues as our protagonist faces new challenges and discovers hidden truths about the world around them. Ancient secrets begin to unravel, revealing connections to events long forgotten.",
            "In this chapter, the stakes are raised as unexpected allies emerge and old enemies resurface. The balance of power shifts, forcing difficult decisions that will shape the future.",
            "A moment of calm before the storm. Characters reflect on their choices and prepare for what lies ahead. Relationships deepen and new bonds are formed in unexpected ways.",
            "Action and suspense dominate as plans are set in motion. Quick thinking and determination are tested as events spiral beyond anyone's control.",
            "Mystery deepens as clues emerge from the shadows. Each revelation raises more questions than answers, leading our characters down a path they never anticipated.",
        ]
        
        chapters_to_create = []
        base_time = timezone.now()
        
        for i in range(count):
            chapter_num = start_number + i
            content_idx = i % len(content_templates)
            
            # Vary word count and publication dates for realism
            word_count = 1200 + (i * 50) % 1000  # Between 1200-2200 words
            pub_date = base_time - timedelta(days=count - i, hours=i % 24)
            
            chapter = Chapter(
                series=series,
                chapter_number=chapter_num,
                title=f'Chapter {chapter_num}: Test Chapter',
                content=content_templates[content_idx],
                word_count=word_count,
                publication_date=pub_date
            )
            chapters_to_create.append(chapter)
            
            # Bulk create in batches of 50 for better performance
            if len(chapters_to_create) >= 50:
                Chapter.objects.bulk_create(chapters_to_create)
                self.stdout.write(f'Created chapters {chapter_num - 49} to {chapter_num}')
                chapters_to_create = []
        
        # Create any remaining chapters
        if chapters_to_create:
            Chapter.objects.bulk_create(chapters_to_create)
            final_chapter = start_number + count - 1
            self.stdout.write(f'Created final batch up to chapter {final_chapter}')
        
        self.stdout.write(self.style.SUCCESS(
            f'\nSuccessfully added {count} chapters to "{series.title}"'
        ))
        self.stdout.write(f'Total chapters in series: {series.chapters.count()}')
