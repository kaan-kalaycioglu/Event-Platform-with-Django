from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.views.generic import TemplateView

urlpatterns = [
    path('', views.index, name='index'),
    path('home/', views.index, name='home'),
    path('index/', views.index, name='index'),
    path('about/', TemplateView.as_view(template_name='SmartEventApp/about.html'), name='about'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # user
    path('add-user-attributes/', views.add_user_attributes, name='add_user_attributes'),
    path('edit-user-attributes/', views.edit_user_attributes , name='edit_user_attributes'),
    path('add-user-interest/', views.add_user_interest, name='add_user_interest'),
    path('interests/', views.interests, name='interests'),
    path('profile/', views.profile, name='profile'),
    path('community/', views.community, name='community'),
    path('profile/add-event', views.add_event, name='add_event'),
    path('profile/settings/', views.profile_settings, name='profile_settings'),
    path('profile/settings/edit/', views.edit_user_attributes, name='profile_settings_edit'),
    path('profile/delete/', views.delete_account, name='delete_account'),
    path('events/', views.events, name='events'),
    path('events/recommendations/', views.personalized_recommendations, name='personalized_recommendations'),
    path('events/event/<slug:slug>/', views.event_detail, name='event_detail'),
    path('events/event/<int:event_id>/comment/add/', views.add_comment, name='add_comment'),
    path('events/event/<int:event_id>/join/', views.join_event, name='join_event'),
    path('events/comments/<int:comment_id>/edit/', views.edit_comment, name='edit_comment'),
    path('events/comments/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
    path('events/comments/<int:comment_id>/like/', views.like_comment, name='like_comment'),
    path('events/comments/<int:comment_id>/likers/', views.get_comment_likers, name='get_comment_likers'),
    path('events/<int:event_id>/like/', views.like_event, name='like_event'),
    path('events/<int:event_id>/favorite/', views.favorite_event, name='favorite_event'),
    path('events/<int:event_id>/likers/', views.get_event_likers, name='get_event_likers'),
    path('events/<int:event_id>/favoriters/', views.get_event_favoriters, name='get_event_favoriters'),

    path('notifications/', views.get_notifications, name='get_notifications'),
    path('notifications/<int:notification_id>/mark-as-read/', views.mark_notification_as_read, name='mark_notification_as_read'),
    path('notifications/mark-all-as-read/', views.mark_all_notifications_as_read, name='mark_all_notifications_as_read'),
    path('notifications/<int:notification_id>/delete/', views.delete_notification, name='delete_notification'),

    path('profile/<str:username>/', views.public_profile, name='public_profile'),
    path('user/<int:user_id>/follow/', views.follow_user, name='follow_user'),
    path('user/<int:user_id>/followers/', views.followers_list, name='followers_list'),
    path('user/<int:user_id>/following/', views.following_list, name='following_list'),
    
    # admin
    path('fetch-dashboard-data/', views.fetch_dashboard_data, name='fetch_dashboard_data'),
    path('add-interest/', views.add_interest, name='add_interest'),
    path('list-interests/', views.list_interests, name='list_interests'),
    path('interest/<int:interest_id>/', views.get_interest_details, name='get_interest_details'),
    path('update-interest/<int:interest_id>/', views.update_interest, name='update_interest'),
    path('delete-interest/<int:interest_id>/', views.delete_interest, name='delete_interest'),
    path('events/approve/<int:event_id>/', views.approve_event, name='approve_event'),
    path('events/edit/<int:event_id>/', views.edit_event, name='edit_event'),
    path('events/delete/<int:event_id>/', views.delete_event, name='delete_event'),
    path('events/<int:event_id>/details/', views.get_event_details, name='get_event_details'),
    path('users/view/<int:user_id>/', views.view_user_profile, name='view_user_profile'),
    path('user/<int:user_id>/ban/', views.ban_user, name='ban_user'),
    path('user/<int:user_id>/unban/', views.unban_user, name='unban_user'),
    path('users/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    path('add_points/', views.add_points, name='add_points'),

    # reset password django with built-in views but user created templates at templates/auth folder
    path(
        'password_reset/',
        auth_views.PasswordResetView.as_view(template_name='auth/password_reset_form.html'),
        name='password_reset'
    ),
    path(
        'password_reset/done/',
        auth_views.PasswordResetDoneView.as_view(template_name='auth/password_reset_done.html'),
        name='password_reset_done'
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(template_name='auth/password_reset_confirm.html'),
        name='password_reset_confirm'
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(template_name='auth/password_reset_complete.html'),
        name='password_reset_complete'
    ),

]
