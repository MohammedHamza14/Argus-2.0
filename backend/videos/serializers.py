from rest_framework import serializers
from .models import Video, MovementEvent

class MovementEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovementEvent
        fields = [
            'id',
            'event_number',
            'start_time',
            'end_time',
            'duration',
            'start_timestamp_str',
            'end_timestamp_str',
            'confidence_avg',
            'peak_moving_people',
        ]

class VideoSerializer(serializers.ModelSerializer):
    movement_events = MovementEventSerializer(many=True, read_only=True)
    original_file_url = serializers.SerializerMethodField()
    summary_file_url = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = [
            'id',
            'original_filename',
            'original_file',
            'original_file_url',
            'file_size',
            'original_duration',
            'fps',
            'width',
            'height',
            'summary_file',
            'summary_file_url',
            'summary_duration',
            'reduction_percentage',
            'status',
            'current_stage',
            'progress_percent',
            'movement_events_count',
            'device_used',
            'error_message',
            'created_at',
            'updated_at',
            'movement_events',
        ]
        read_only_fields = [
            'id',
            'file_size',
            'original_duration',
            'fps',
            'width',
            'height',
            'summary_file',
            'summary_duration',
            'reduction_percentage',
            'status',
            'current_stage',
            'progress_percent',
            'movement_events_count',
            'device_used',
            'error_message',
            'created_at',
            'updated_at',
        ]

    def get_original_file_url(self, obj):
        if obj.original_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.original_file.url)
            return obj.original_file.url
        return None

    def get_summary_file_url(self, obj):
        if obj.summary_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.summary_file.url)
            return obj.summary_file.url
        return None

class VideoUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Video
        fields = ['id', 'original_file']
