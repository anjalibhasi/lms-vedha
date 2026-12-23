# courses/views.py
import json
import mimetypes
import os

from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponse
from django.template.loader import get_template
from django.utils import timezone
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
import os
from groq import Groq
from .models import Course, CourseModule, CourseMaterial, Enrollment, Certificate
from accounts.models import Student, Teacher


# ----------------------------------------------------------------------
#  HELPERS
# ----------------------------------------------------------------------
def require_student_login(view_func):
    """Redirect to the student-login page if the session does not contain a student."""
    def wrapper(request, *args, **kwargs):
        if "student_email" not in request.session:
            messages.error(request, "Please login as student first.")
            return redirect("accounts:student_login")
        return view_func(request, *args, **kwargs)
    return wrapper


def require_teacher_login(view_func):
    """Redirect to the teacher-login page if the session does not contain a teacher."""
    def wrapper(request, *args, **kwargs):
        if "teacher_email" not in request.session:
            messages.error(request, "Please login as teacher first.")
            return redirect("accounts:teacher_login")
        return view_func(request, *args, **kwargs)
    return wrapper


# ----------------------------------------------------------------------
#  STUDENT VIEWS
# ----------------------------------------------------------------------
@require_student_login
def course_list(request):
    """Show all published courses (public catalogue)."""
    courses = Course.objects.filter(is_published=True).order_by("-created_at")
    return render(request, "course_list.html", {"courses": courses})


@require_student_login
def course_detail(request, pk):
    """
    Show a single course.
    * If enrolled → show modules + materials + progress
    * If not enrolled → show description + enroll button (POST form)
    """
    course = get_object_or_404(Course, pk=pk)
    student = get_object_or_404(Student, email=request.session["student_email"])

    enrollment = Enrollment.objects.filter(student=student, course=course).first()

    modules_qs = course.modules.order_by("order")
    total_modules = modules_qs.count()

    progress = enrollment.progress if enrollment else 0

    context = {
        "course": course,
        "modules": modules_qs,
        "enrollment": enrollment,
        "progress": progress,
        "total_modules": total_modules,
        "can_view_materials": bool(enrollment),
        "enrolled_count": Enrollment.objects.filter(course=course).count(),
    }

    return render(request, "course_detail.html", context)


@require_student_login
def enroll_course(request, pk):
    """Enroll the student — only on POST, only if no active course exists."""
    course = get_object_or_404(Course, pk=pk)
    student = get_object_or_404(Student, email=request.session["student_email"])

    if request.method != "POST":
        messages.warning(request, "Please use the enroll button to join this course.")
        return redirect("courses:course_detail", pk=pk)

    # Check if student already has an active (incomplete) course
    active_enrollment = Enrollment.objects.filter(
        student=student,
        progress__lt=100
    ).first()

    if active_enrollment:
        messages.error(
            request,
            f"You must complete '{active_enrollment.course.title}' "
            f"({active_enrollment.progress}%) before enrolling in a new course."
        )
        return redirect("courses:course_detail", pk=active_enrollment.course.pk)

    # Safe to enroll — no active course
    enrollment, created = Enrollment.objects.get_or_create(student=student, course=course)

    if created:
        messages.success(request, f"Successfully enrolled in '{course.title}'! Start learning now.")
    else:
        messages.info(request, "You are already enrolled in this course.")

    return redirect("courses:course_detail", pk=pk)


@require_student_login
def serve_material_file(request, material_id):
    """Serve file — only to enrolled students."""
    material = get_object_or_404(CourseMaterial, pk=material_id)

    student = get_object_or_404(Student, email=request.session["student_email"])
    if not Enrollment.objects.filter(
        student=student, course=material.module.course
    ).exists():
        messages.error(request, "You must be enrolled to access this material.")
        return redirect("courses:course_detail", pk=material.module.course.pk)

    if not material.file:
        raise Http404("No file attached.")

    file_path = material.file.path
    content_type, _ = mimetypes.guess_type(file_path)
    if not content_type:
        content_type = "application/octet-stream"

    response = FileResponse(open(file_path, "rb"), content_type=content_type)
    response["Content-Disposition"] = f'inline; filename="{os.path.basename(file_path)}"'
    return response


@require_student_login
def my_courses(request):
    """List of courses the student is enrolled in."""
    student = get_object_or_404(Student, email=request.session["student_email"])
    enrollments = Enrollment.objects.filter(student=student).select_related("course").order_by("-course__created_at")
    return render(request, "my_courses.html", {"enrollments": enrollments})


@require_student_login
def unenroll(request, pk):
    """Unenroll from a course — only on POST."""
    course = get_object_or_404(Course, pk=pk)
    student = get_object_or_404(Student, email=request.session["student_email"])

    if request.method == "POST":
        deleted, _ = Enrollment.objects.filter(student=student, course=course).delete()
        if deleted:
            messages.success(request, f"You have unenrolled from '{course.title}'.")
        else:
            messages.info(request, "You were not enrolled in this course.")

    return redirect("courses:course_detail", pk=pk)


# ----------------------------------------------------------------------
#  TEACHER VIEWS
# ----------------------------------------------------------------------
@require_teacher_login
def teacher_courses(request):
    teacher = get_object_or_404(Teacher, email=request.session["teacher_email"])
    courses = Course.objects.filter(created_by=teacher).order_by("-created_at")

    # Add enrollment and progress data for each course
    courses_with_stats = []
    for course in courses:
        enrollments = Enrollment.objects.filter(course=course).select_related('student')
        enrolled_count = enrollments.count()

        # Calculate average progress
        if enrolled_count > 0:
            total_progress = sum(enrollment.progress for enrollment in enrollments)
            avg_progress = round(total_progress / enrolled_count, 1)
        else:
            avg_progress = 0

        # Count completed students
        completed_count = enrollments.filter(progress=100).count()

        courses_with_stats.append({
            'course': course,
            'enrolled_count': enrolled_count,
            'avg_progress': avg_progress,
            'completed_count': completed_count,
            'enrollments': enrollments[:5]  # Show first 5 students for preview
        })

    return render(request, "teacher_courses.html", {
        "courses_with_stats": courses_with_stats,
        "total_courses": courses.count()
    })


@require_teacher_login
def course_enrollments(request, pk):
    """View detailed enrollment and progress data for a specific course"""
    course = get_object_or_404(Course, pk=pk)

    # Verify teacher owns this course
    teacher = get_object_or_404(Teacher, email=request.session["teacher_email"])
    if course.created_by != teacher:
        messages.error(request, "You don't have permission to view this course.")
        return redirect("courses:teacher_courses")

    enrollments = Enrollment.objects.filter(course=course).select_related('student').order_by('-enrolled_at')

    # Calculate statistics
    total_enrolled = enrollments.count()
    completed_count = enrollments.filter(progress=100).count()
    in_progress_count = enrollments.filter(progress__gt=0, progress__lt=100).count()
    not_started_count = enrollments.filter(progress=0).count()

    if total_enrolled > 0:
        avg_progress = round(sum(e.progress for e in enrollments) / total_enrolled, 1)
        completion_rate = round((completed_count / total_enrolled) * 100, 1)
    else:
        avg_progress = 0
        completion_rate = 0

    context = {
        'course': course,
        'enrollments': enrollments,
        'stats': {
            'total_enrolled': total_enrolled,
            'completed_count': completed_count,
            'in_progress_count': in_progress_count,
            'not_started_count': not_started_count,
            'avg_progress': avg_progress,
            'completion_rate': completion_rate,
        }
    }

    return render(request, "course_enrollments.html", context)


@require_teacher_login
def create_course(request):
    if request.method == "POST":
        title = request.POST.get("title")
        description = request.POST.get("description")
        domain = request.POST.get("domain")
        difficulty = request.POST.get("difficulty")

        teacher = get_object_or_404(Teacher, email=request.session["teacher_email"])

        course = Course.objects.create(
            title=title,
            description=description,
            domain=domain,
            difficulty=difficulty,
            created_by=teacher,
        )
        messages.success(request, "Course created successfully.")
        return redirect("courses:edit_course", pk=course.pk)

    return render(request, "create_course.html")


@require_teacher_login
def generate_structure(request, pk):
    course = get_object_or_404(Course, pk=pk)

    api_key = os.environ.get("GROQ_API_KEY") or getattr(settings, "GROQ_API_KEY", None)
    if not api_key:
        messages.error(request, "AI service not available.")
        return redirect("courses:edit_course", pk=pk)

    client = Groq(api_key=api_key)

    prompt = f"""
Generate a structured outline for the course "{course.title}" in domain "{course.domain}" at {course.difficulty} level.
Create 6–10 logical, progressive modules.
For each module provide:
- title
- description (1–2 sentences)

Output **only valid JSON**:
{{
  "modules": [
    {{"title": "...", "description": "..."}},
    ...
  ]
}}
"""

    try:
        completion = client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama-3.1-8b-instant",
            temperature=0.7,
            max_tokens=1200,
        )
        raw = completion.choices[0].message.content.strip()

        if raw.startswith("```json"):
            raw = raw.split("```json")[1].split("```")[0].strip()

        data = json.loads(raw)
        modules_list = data.get("modules", [])

        if not modules_list:
            raise ValueError("No modules returned.")

        for idx, m in enumerate(modules_list, start=1):
            CourseModule.objects.create(
                course=course,
                title=m.get("title", f"Module {idx}"),
                description=m.get("description", ""),
                order=idx,
                ai_generated=True,
            )

        messages.success(request, f"Generated {len(modules_list)} modules.")
    except Exception as exc:
        messages.error(request, f"Failed to generate structure: {exc}")

    return redirect("courses:edit_course", pk=pk)


@require_teacher_login
def view_module_materials(request, module_pk):
    module = get_object_or_404(CourseModule, pk=module_pk)
    teacher = get_object_or_404(Teacher, email=request.session["teacher_email"])
    
    if module.course.created_by != teacher:
        messages.error(request, "You are not authorized to view this module.")
        return redirect("courses:teacher_courses")
    
    materials = module.materials.order_by("order")
    return render(request, "view_module_materials.html", {
        "module": module,
        "materials": materials
    })


@require_teacher_login
def edit_course(request, pk):
    course = get_object_or_404(Course, pk=pk)
    teacher = get_object_or_404(Teacher, email=request.session["teacher_email"])

    if course.created_by != teacher:
        messages.error(request, "You are not authorized to edit this course.")
        return redirect("teacher_dashboard")

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "update_course":
            course.title = request.POST.get("title", course.title)
            course.description = request.POST.get("description", course.description)
            course.domain = request.POST.get("domain", course.domain)
            course.difficulty = request.POST.get("difficulty", course.difficulty)
            course.estimated_duration = request.POST.get("estimated_duration", course.estimated_duration)
            course.save()
            messages.success(request, "Course updated successfully.")

        elif action == "add_module":
            module_title = request.POST.get("module_title")
            module_description = request.POST.get("module_description", "")
            if module_title:
                new_order = course.modules.count() + 1
                CourseModule.objects.create(
                    course=course,
                    title=module_title,
                    description=module_description,
                    order=new_order,
                )
                messages.success(request, "Module added successfully.")
            else:
                messages.error(request, "Module title is required.")

        elif action == "edit_module":
            module_id = request.POST.get("module_id")
            module_title = request.POST.get("edit_module_title")
            module_description = request.POST.get("edit_module_description", "")
            if module_id and module_title:
                try:
                    module = CourseModule.objects.get(pk=module_id, course=course)
                    module.title = module_title
                    module.description = module_description
                    module.save()
                    messages.success(request, "Module updated successfully.")
                except CourseModule.DoesNotExist:
                    messages.error(request, "Module not found.")
            else:
                messages.error(request, "Module title is required.")

        return redirect("courses:edit_course", pk=pk)

    modules = course.modules.order_by("order")
    return render(request, "edit_course.html", {"course": course, "modules": modules})


@require_teacher_login
def upload_material(request, module_pk):
    module = get_object_or_404(CourseModule, pk=module_pk)
    course = module.course

    if request.method == "POST":
        title = request.POST.get("title")
        content = request.POST.get("content", "")
        material_type = request.POST.get("material_type")
        file = request.FILES.get("file")

        if not title:
            messages.error(request, "Title is required.")
            return render(request, "upload_material.html", {"module": module})
        elif not material_type:
            messages.error(request, "Material type is required.")
            return render(request, "upload_material.html", {"module": module})
        else:
            CourseMaterial.objects.create(
                module=module,
                title=title,
                material_type=material_type,
                content=content,
                file=file,
                order=module.materials.count() + 1,
            )
            messages.success(request, "Material added successfully.")
            return redirect("courses:edit_course", pk=course.pk)

    return render(request, "upload_material.html", {"module": module})


@require_teacher_login
def publish_course(request, pk):
    course = get_object_or_404(Course, pk=pk)

    if not course.modules.exists():
        messages.warning(request, "Cannot publish — add modules first.")
    else:
        course.is_published = True
        course.save()
        messages.success(request, "Course published successfully.")

    return redirect("courses:edit_course", pk=pk)


@require_teacher_login
def delete_course(request, pk):
    """Delete a course (teacher only)"""
    course = get_object_or_404(Course, pk=pk)
    
    if request.method == "POST":
        course_title = course.title
        course.delete()
        messages.success(request, f"Course '{course_title}' deleted successfully.")
        return redirect("courses:teacher_courses")
    
    # GET request - show confirmation page
    return render(request, "confirm_delete_course.html", {"course": course})


@require_student_login
def my_certificates(request):
    student = get_object_or_404(Student, email=request.session["student_email"])
    certificates = Certificate.objects.filter(student=student).select_related('course', 'enrollment')
    return render(request, "my_certificates.html", {"certificates": certificates})


@require_student_login
def view_certificate(request, certificate_id):
    student = get_object_or_404(Student, email=request.session["student_email"])
    certificate = get_object_or_404(Certificate, certificate_id=certificate_id, student=student)
    return render(request, "certificate.html", {"certificate": certificate})


@require_student_login
def download_certificate(request, certificate_id):
    student = get_object_or_404(Student, email=request.session["student_email"])
    certificate = get_object_or_404(Certificate, certificate_id=certificate_id, student=student)
    
    # Create PDF
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'Title',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=1,  # Center
        textColor=HexColor('#2c3e50')
    )
    
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=16,
        spaceAfter=20,
        alignment=1,
        textColor=HexColor('#7f8c8d')
    )
    
    content_style = ParagraphStyle(
        'Content',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=15,
        alignment=0
    )
    
    story = []
    
    # Title
    story.append(Paragraph("Certificate of Completion", title_style))
    story.append(Spacer(1, 0.5*inch))
    
    # Subtitle
    story.append(Paragraph("Vedha Learning Management System", subtitle_style))
    story.append(Spacer(1, 0.5*inch))
    
    # Certificate content
    story.append(Paragraph(f"This is to certify that", content_style))
    story.append(Spacer(1, 0.2*inch))
    
    story.append(Paragraph(f"<b>{certificate.student.name}</b>", ParagraphStyle(
        'Name',
        parent=content_style,
        fontSize=18,
        alignment=1,
        textColor=HexColor('#2c3e50')
    )))
    story.append(Spacer(1, 0.2*inch))
    
    story.append(Paragraph("has successfully completed the course", content_style))
    story.append(Spacer(1, 0.2*inch))
    
    story.append(Paragraph(f"<b>{certificate.course.title}</b>", ParagraphStyle(
        'Course',
        parent=content_style,
        fontSize=16,
        alignment=1,
        textColor=HexColor('#5d8a7b')
    )))
    story.append(Spacer(1, 0.3*inch))
    
    # Details
    story.append(Paragraph(f"<b>Certificate ID:</b> {certificate.certificate_id}", content_style))
    story.append(Paragraph(f"<b>Grade:</b> {certificate.get_grade_display()}", content_style))
    story.append(Paragraph(f"<b>Issued Date:</b> {certificate.issued_at.strftime('%B %d, %Y')}", content_style))
    story.append(Paragraph(f"<b>Course Domain:</b> {certificate.course.domain}", content_style))
    story.append(Paragraph(f"<b>Difficulty:</b> {certificate.course.get_difficulty_display()}", content_style))
    
    story.append(Spacer(1, 0.5*inch))
    story.append(Paragraph("Congratulations on your achievement!", ParagraphStyle(
        'Congrats',
        parent=content_style,
        fontSize=14,
        alignment=1,
        textColor=HexColor('#5d8a7b')
    )))
    
    doc.build(story)
    buffer.seek(0)
    
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Certificate_{certificate.certificate_id}.pdf"'
    return response