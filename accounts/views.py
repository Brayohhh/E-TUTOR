from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count
from .forms import RegisterForm, LoginForm, CourseForm
from .models import Profile, Course, Enrollment
from .models import Student

def register(request):

    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():

            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password']
            )

            Profile.objects.create(
                user=user,
                role=form.cleaned_data['role']
            )

            messages.success(request, 'Registration successful! Please login.')
            return redirect('login')

    else:
        form = RegisterForm()

    return render(
        request,
        'accounts/register.html',
        {'form': form}
    )


def login_view(request):
    if request.user.is_authenticated:
        # if already logged in, redirect to role-specific dashboard
        try:
            profile = Profile.objects.get(user=request.user)
            if profile.role == 'student':
                return redirect('student_dashboard')
            else:
                return redirect('lecturer_dashboard')
        except Profile.DoesNotExist:
            return redirect('student_dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user_role = form.cleaned_data['user_role']
            
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                # Check if user has the correct role
                try:
                    profile = Profile.objects.get(user=user)
                    if profile.role == user_role:
                        login(request, user)
                        # handle "remember me": if not checked, expire on browser close
                        remember = request.POST.get('remember_me')
                        if not remember:
                            request.session.set_expiry(0)
                        # else use default session expiry
                        messages.success(request, f'Welcome back, {user.username}!')
                        
                        # Redirect based on role
                        if user_role == 'student':
                            return redirect('student_dashboard')
                        else:
                            return redirect('lecturer_dashboard')
                    else:
                        messages.error(request, f'You are registered as a {profile.role}, not a {user_role}.')
                except Profile.DoesNotExist:
                    messages.error(request, 'User profile not found.')
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    
    return render(
        request,
        'accounts/login.html',
        {'form': form}
    )


@login_required(login_url='login')
def student_dashboard(request):
    profile = getattr(request.user, 'profile', None)
    enrolled_count = 0
    active_courses = []

    if profile and profile.is_student:
        active_courses = profile.enrolled_courses.select_related('instructor').all()
        enrolled_count = active_courses.count()

    return render(request, 'accounts/student_dashboard.html', {
        'enrolled_count': enrolled_count,
        'active_courses': active_courses,
    })


@login_required(login_url='login')
def lecturer_dashboard(request):
    profile = getattr(request.user, 'profile', None)
    if not profile or not profile.is_lecturer:
        messages.error(request, 'Only lecturers can access the lecturer dashboard.')
        return redirect('login')

    my_courses = Course.objects.filter(instructor=request.user).annotate(student_count=Count('enrollments'))
    course_count = my_courses.count()
    total_enrollments = Enrollment.objects.filter(course__in=my_courses).count()
    total_students = Enrollment.objects.filter(course__in=my_courses).values('student').distinct().count()

    return render(request, 'accounts/lecturer_dashboard.html', {
        'my_courses': my_courses,
        'course_count': course_count,
        'total_enrollments': total_enrollments,
        'total_students': total_students,
    })


@login_required(login_url='login')
def create_course(request):
    profile = getattr(request.user, 'profile', None)
    if not profile or not profile.is_lecturer:
        messages.error(request, 'Only lecturers can create courses.')
        return redirect('lecturer_dashboard')

    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save(commit=False)
            course.instructor = request.user
            course.save()
            messages.success(request, 'Course created successfully.')
            return redirect('lecturer_dashboard')
    else:
        form = CourseForm()

    return render(request, 'accounts/create_course.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')

@login_required(login_url='login')
def courses(request):
    profile = getattr(request.user, 'profile', None)
    courses = Course.objects.select_related('instructor').all()
    enrolled_ids = set()
    allow_enroll = False

    if profile and profile.is_student:
        enrolled_ids = set(profile.enrolled_courses.values_list('pk', flat=True))
        allow_enroll = True

    return render(request, 'accounts/courses.html', {
        'courses': courses,
        'enrolled_ids': enrolled_ids,
        'allow_enroll': allow_enroll,
    })


@login_required(login_url='login')
def enroll_course(request, course_id):
    profile = getattr(request.user, 'profile', None)
    if request.method != 'POST' or not profile or not profile.is_student:
        return redirect('courses')

    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        messages.error(request, 'Course not found.')
        return redirect('courses')

    enrollment, created = Enrollment.objects.get_or_create(student=profile, course=course)
    if created:
        messages.success(request, f'You have been enrolled in {course.title}.')
    else:
        messages.info(request, f'You are already enrolled in {course.title}.')

    return redirect('enrolled_courses')


@login_required(login_url='login')
def enrolled_courses(request):
    profile = getattr(request.user, 'profile', None)
    courses = Course.objects.none()

    if profile and profile.is_student:
        courses = profile.enrolled_courses.select_related('instructor').all()

    return render(request, 'accounts/enrolled_courses.html', {
        'courses': courses,
    })


def home(request):
    return render(request, 'home.html')
def profile(request):
    return render(request, 'accounts/profile.html')
from .forms import ProfilePictureForm
from .models import Student

def profile(request):
    student = Student.objects.get(user=request.user)

    if request.method == 'POST':
        form = ProfilePictureForm(
            request.POST,
            request.FILES,
            instance=student
        )

        if form.is_valid():
            form.save()
            return redirect('profile')

    else:
        form = ProfilePictureForm(instance=student)

    return render(request, 'profile.html', {
        'student': student,
        'form': form
    })
def profile(request):
    student, created = Student.objects.get_or_create(
        user=request.user
    )

    return render(request, 'accounts/profile.html', {
    'student': student
})