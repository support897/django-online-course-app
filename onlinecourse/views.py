from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views import generic
from django.contrib.auth.decorators import login_required
from .models import Course, Enrollment, Submission, Choice


class CourseListView(generic.ListView):
    template_name = "onlinecourse/course_list_bootstrap.html"
    context_object_name = "course_list"

    def get_queryset(self):
        return Course.objects.order_by("-total_enrollment")[:10]


class CourseDetailView(generic.DetailView):
    model = Course
    template_name = "onlinecourse/course_details_bootstrap.html"


@login_required
def enroll(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    enrollment, created = Enrollment.objects.get_or_create(user=request.user, course=course)
    if created:
        course.total_enrollment += 1
        course.save()
    return HttpResponseRedirect(reverse("onlinecourse:course_details", args=(course.id,)))


@login_required
def submit(request, course_id):
    course = get_object_or_404(Course, pk=course_id)
    enrollment = get_object_or_404(Enrollment, user=request.user, course=course)
    submission = Submission.objects.create(enrollment=enrollment)
    for key, value in request.POST.items():
        if key.startswith("choice_"):
            submission.choices.add(Choice.objects.get(pk=value))
    submission.save()
    return HttpResponseRedirect(reverse("onlinecourse:show_exam_result", args=(course.id, submission.id)))


@login_required
def show_exam_result(request, course_id, submission_id):
    course = get_object_or_404(Course, pk=course_id)
    submission = get_object_or_404(Submission, pk=submission_id)
    selected_ids = list(submission.choices.values_list("id", flat=True))
    total_grade = 0
    score = 0
    for question in course.question_set.all():
        total_grade += question.grade
        if question.is_get_score([cid for cid in selected_ids if Choice.objects.get(pk=cid).question_id == question.id]):
            score += question.grade
    grade_percent = round(score / total_grade * 100) if total_grade else 0
    context = {
        "course": course,
        "score": score,
        "total_grade": total_grade,
        "grade_percent": grade_percent,
    }
    return render(request, "onlinecourse/exam_result_bootstrap.html", context)
