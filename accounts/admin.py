from django.contrib import admin
from .models import Profile, Course, Enrollment

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')
    search_fields = ('user__username', 'role')

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('title', 'level', 'lessons', 'instructor')
    search_fields = ('title', 'instructor__username')
    list_filter = ('level',)

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('student', 'course', 'enrolled_on')
    search_fields = ('student__user__username', 'course__title')
    list_filter = ('enrolled_on',)