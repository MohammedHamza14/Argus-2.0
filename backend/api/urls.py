from django.urls import path
from videos.views import (
    VideoListCreateView,
    VideoDetailView,
    StartProcessingView,
    VideoMovementEventsView,
    DownloadSummaryView,
    OriginalVideoView,
    DashboardStatsView,
)

urlpatterns = [
    # Dashboard
    path('dashboard/stats/', DashboardStatsView.as_view(), name='dashboard_stats'),
    
    # Videos
    path('videos/', VideoListCreateView.as_view(), name='video_list_create'),
    path('videos/upload/', VideoListCreateView.as_view(), name='video_upload'),
    path('videos/<uuid:video_id>/', VideoDetailView.as_view(), name='video_detail'),
    path('videos/<uuid:video_id>/process/', StartProcessingView.as_view(), name='video_start_processing'),
    path('videos/<uuid:video_id>/events/', VideoMovementEventsView.as_view(), name='video_movement_events'),
    path('videos/<uuid:video_id>/download/', DownloadSummaryView.as_view(), name='video_download_summary'),
    path('videos/<uuid:video_id>/original/', OriginalVideoView.as_view(), name='video_access_original'),
]
