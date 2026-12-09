import uuid
from django.db import models

class Video(models.Model):
    STATUS_CHOICES = [
        ('UPLOADED', 'Uploaded'),
        ('PREPARING', 'Preparing Video'),
        ('DETECTING', 'Detecting Humans'),
        ('TRACKING', 'Tracking Human Movement'),
        ('ANALYZING', 'Identifying Movement Events'),
        ('EXTRACTING', 'Extracting Relevant Clips'),
        ('OVERLAYING', 'Adding Original Timestamps'),
        ('COMBINING', 'Combining Clips'),
        ('GENERATING', 'Generating Final MP4'),
        ('COMPLETED', 'Completed'),
        ('NO_MOVEMENT', 'No Human Movement Detected'),
        ('FAILED', 'Processing Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    original_filename = models.CharField(max_length=255)
    original_file = models.FileField(upload_to='originals/')
    file_size = models.BigIntegerField(default=0)
    original_duration = models.FloatField(default=0.0)
    fps = models.FloatField(default=0.0)
    width = models.IntegerField(default=0)
    height = models.IntegerField(default=0)

    # Summarized Video
    summary_file = models.FileField(upload_to='summaries/', null=True, blank=True)
    summary_duration = models.FloatField(default=0.0)
    reduction_percentage = models.FloatField(default=0.0)

    # Processing State
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default='UPLOADED')
    current_stage = models.CharField(max_length=255, default='Video uploaded. Ready for processing.')
    progress_percent = models.FloatField(default=0.0)
    movement_events_count = models.IntegerField(default=0)
    device_used = models.CharField(max_length=32, default='cpu')
    error_message = models.TextField(blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.original_filename} ({self.status})"

class MovementEvent(models.Model):
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name='movement_events')
    event_number = models.IntegerField(default=1)
    start_time = models.FloatField(help_text="Start time in seconds")
    end_time = models.FloatField(help_text="End time in seconds")
    duration = models.FloatField(help_text="Duration in seconds")
    start_timestamp_str = models.CharField(max_length=32, default="00:00:00")
    end_timestamp_str = models.CharField(max_length=32, default="00:00:00")
    confidence_avg = models.FloatField(default=0.0)
    peak_moving_people = models.IntegerField(default=1)

    class Meta:
        ordering = ['start_time']

    def __str__(self):
        return f"Event {self.event_number}: {self.start_timestamp_str} - {self.end_timestamp_str}"
