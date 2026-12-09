import os
from pathlib import Path
from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from django.db.models import Sum, Count, Q
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Video, MovementEvent
from .serializers import VideoSerializer, VideoUploadSerializer, MovementEventSerializer
from processing.tasks import trigger_video_processing
from summarization.video_generator import probe_video_metadata
from summarization.timestamp_generator import format_seconds_to_timestamp

SUPPORTED_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv', '.wmv'}

class VideoListCreateView(APIView):
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request):
        """List all uploaded videos in chronological order."""
        videos = Video.objects.all().order_by('-created_at')
        serializer = VideoSerializer(videos, many=True, context={'request': request})
        return Response(serializer.data)

    def post(self, request):
        """Upload a new CCTV video file."""
        if 'file' not in request.FILES:
            return Response({'error': 'No video file provided in request.'}, status=status.HTTP_400_BAD_REQUEST)

        file_obj = request.FILES['file']
        ext = os.path.splitext(file_obj.name)[1].lower()

        if ext not in SUPPORTED_EXTENSIONS:
            return Response({
                'error': f"Unsupported video format '{ext}'. Supported formats are: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            }, status=status.HTTP_400_BAD_REQUEST)

        # Create Video instance
        video = Video.objects.create(
            original_filename=file_obj.name,
            original_file=file_obj,
            file_size=file_obj.size,
            status='UPLOADED',
            current_stage='Video uploaded successfully. Ready to process.'
        )

        # Attempt to probe duration immediately
        try:
            meta = probe_video_metadata(video.original_file.path)
            if meta['duration'] > 0:
                video.original_duration = round(meta['duration'], 2)
                video.fps = meta['fps']
                video.width = meta['width']
                video.height = meta['height']
                video.save()
        except Exception:
            pass

        # Check if user requested auto_process
        auto_process = request.data.get('auto_process', 'true').lower() in ('true', '1', 'yes')
        dispatch_method = None
        if auto_process:
            dispatch_method = trigger_video_processing(str(video.id))

        serializer = VideoSerializer(video, context={'request': request})
        data = serializer.data
        data['dispatch_method'] = dispatch_method
        return Response(data, status=status.HTTP_201_CREATED)

class VideoDetailView(APIView):
    def get(self, request, video_id):
        """Get complete video details, current stage, and progress."""
        try:
            video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            return Response({'error': 'Video not found.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = VideoSerializer(video, context={'request': request})
        return Response(serializer.data)

    def delete(self, request, video_id):
        """Delete video and its associated media files."""
        try:
            video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            return Response({'error': 'Video not found.'}, status=status.HTTP_404_NOT_FOUND)

        # Delete physical files
        if video.original_file and os.path.exists(video.original_file.path):
            try:
                os.remove(video.original_file.path)
            except Exception:
                pass

        if video.summary_file and os.path.exists(video.summary_file.path):
            try:
                os.remove(video.summary_file.path)
            except Exception:
                pass

        video.delete()
        return Response({'message': 'Video deleted successfully.'}, status=status.HTTP_204_NO_CONTENT)

class StartProcessingView(APIView):
    def post(self, request, video_id):
        """Starts processing for an uploaded video."""
        try:
            video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            return Response({'error': 'Video not found.'}, status=status.HTTP_404_NOT_FOUND)

        if video.status in ['PREPARING', 'DETECTING', 'TRACKING', 'ANALYZING', 'EXTRACTING', 'OVERLAYING', 'COMBINING', 'GENERATING']:
            return Response({'message': 'Video is already being processed.', 'status': video.status})

        video.status = 'PREPARING'
        video.current_stage = 'Queued for human movement detection...'
        video.progress_percent = 2.0
        video.error_message = ''
        video.save()

        dispatch_method = trigger_video_processing(str(video.id))
        return Response({
            'message': 'Video processing initiated successfully.',
            'video_id': str(video.id),
            'status': video.status,
            'dispatch_method': dispatch_method
        }, status=status.HTTP_200_OK)

class VideoMovementEventsView(APIView):
    def get(self, request, video_id):
        """Get all detected movement events for a video."""
        try:
            video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            return Response({'error': 'Video not found.'}, status=status.HTTP_404_NOT_FOUND)

        events = video.movement_events.all().order_by('event_number')
        serializer = MovementEventSerializer(events, many=True)
        return Response({
            'video_id': str(video.id),
            'total_events': events.count(),
            'events': serializer.data
        })

class DownloadSummaryView(APIView):
    def get(self, request, video_id):
        """Download or stream the generated summarized MP4 video."""
        try:
            video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            raise Http404("Video not found.")

        if not video.summary_file or not os.path.exists(video.summary_file.path):
            return Response({'error': 'Summarized video is not available or has not completed.'}, status=status.HTTP_404_NOT_FOUND)

        filename = f"summary_{video.original_filename}"
        if not filename.lower().endswith('.mp4'):
            filename = os.path.splitext(filename)[0] + '.mp4'

        response = FileResponse(open(video.summary_file.path, 'rb'), content_type='video/mp4')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

class OriginalVideoView(APIView):
    def get(self, request, video_id):
        """Access or stream original uploaded video."""
        try:
            video = Video.objects.get(id=video_id)
        except Video.DoesNotExist:
            raise Http404("Video not found.")

        if not video.original_file or not os.path.exists(video.original_file.path):
            return Response({'error': 'Original video file not found.'}, status=status.HTTP_404_NOT_FOUND)

        response = FileResponse(open(video.original_file.path, 'rb'))
        response['Content-Disposition'] = f'inline; filename="{video.original_filename}"'
        return response

class DashboardStatsView(APIView):
    def get(self, request):
        """Aggregates surveillance dashboard metrics."""
        total_videos = Video.objects.count()
        processing_count = Video.objects.filter(
            status__in=['PREPARING', 'DETECTING', 'TRACKING', 'ANALYZING', 'EXTRACTING', 'OVERLAYING', 'COMBINING', 'GENERATING']
        ).count()
        completed_count = Video.objects.filter(status='COMPLETED').count()
        failed_count = Video.objects.filter(status='FAILED').count()
        no_movement_count = Video.objects.filter(status='NO_MOVEMENT').count()

        totals = Video.objects.filter(status='COMPLETED').aggregate(
            total_orig=Sum('original_duration'),
            total_sum=Sum('summary_duration')
        )

        total_orig_sec = totals['total_orig'] or 0.0
        total_sum_sec = totals['total_sum'] or 0.0

        overall_reduction = 0.0
        if total_orig_sec > 0:
            overall_reduction = round(((total_orig_sec - total_sum_sec) / total_orig_sec) * 100.0, 1)

        time_saved_sec = max(0.0, total_orig_sec - total_sum_sec)

        return Response({
            'total_videos': total_videos,
            'processing_count': processing_count,
            'completed_count': completed_count,
            'failed_count': failed_count,
            'no_movement_count': no_movement_count,
            'total_original_duration_seconds': round(total_orig_sec, 1),
            'total_original_duration_formatted': format_seconds_to_timestamp(total_orig_sec),
            'total_summary_duration_seconds': round(total_sum_sec, 1),
            'total_summary_duration_formatted': format_seconds_to_timestamp(total_sum_sec),
            'time_saved_formatted': format_seconds_to_timestamp(time_saved_sec),
            'overall_reduction_percentage': overall_reduction,
        })
