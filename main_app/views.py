from django.contrib.auth import login
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render, get_object_or_404
from .forms import ProfileForm
from django.core.mail import EmailMessage
from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
from django.urls import reverse
from django.conf import settings 
from django.db import IntegrityError, transaction
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.models import User
from .models import (
    LearningLevel,
    Programme,
    ProgrammePrerequisite,
    Subject,
    Module,
    Lesson,
    LessonContentBlock,
    Question,
    AnswerOption,
    Assessment,
    AssessmentQuestion,
    AssessmentAttempt,
    AssessmentResponse,
    LessonAttempt,
    LessonAttemptBlockState,
    LessonResponse,
)


def home(request):
    return render(request, 'home.html')


def signup(request):
    if request.user.is_authenticated:
        return redirect('/dashboard')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('complete_profile')
    else:
        form = UserCreationForm()

    return render(request, 'registration/signup.html', {'form': form})

@login_required
def complete_profile(request):
    profile = request.user.profile

    if profile.is_complete:
        return redirect('/dashboard')

    if request.method == 'POST':
        form = ProfileForm(
            request.POST,
            request.FILES,
            instance = profile
        )

        if form.is_valid():
            form.save()

            profile.is_complete = True
            profile.email_verified = False
            profile.save()

            send_verification_email(request.user)

            return redirect('email_verification_sent')
    else:
        form = ProfileForm(
            instance = profile,
            initial = {
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'email': request.user.email
            }
        )

    
    return render(request, 'complete_profile.html', {'form': form})



@login_required
def dashboard(request):
    programmes = Programme.objects.filter(
        is_active=True
    ).select_related(
        'learning_level'
    ).order_by(
        'learning_level__sequence',
        'sequence'
    )

    # Store the IDs of programmes the learner can access
    unlocked_programme_ids = set()

    # Find the learner's passed promotion assessments
    passed_promotion_programme_ids = set(
        AssessmentAttempt.objects.filter(
            user=request.user,
            status='SUBMITTED',
            is_passed=True,
            assessment__purpose='PROMOTION'
        ).values_list(
            'assessment__programme_id',
            flat=True
        )
    )

    passed_placement_programme_ids = set(
        AssessmentAttempt.objects.filter(
            user=request.user,
            status='SUBMITTED',
            is_passed=True,
            attempt_type='PLACEMENT',
            assessment__purpose='PLACEMENT'
        ).values_list(
            'assessment__programme_id',
            flat=True
        )
    )

    # Check each programme's access requirements
    for programme in programmes:

        # Find the programmes required before accessing this programme
        prerequisites = programme.prerequisites.all()

        # Programmes without prerequisites are available by default
        if not prerequisites.exists():
            unlocked_programme_ids.add(programme.id)
            continue

        # Check whether every prerequisite has been completed
        all_prerequisites_passed = True

        for prerequisite in prerequisites:

            if (
                prerequisite.prerequisite_programme_id not in passed_promotion_programme_ids
                and programme.id not in passed_placement_programme_ids
            ):
                all_prerequisites_passed = False
                break

        if all_prerequisites_passed:
            unlocked_programme_ids.add(programme.id)


    latest_attempts = AssessmentAttempt.objects.filter(
        user=request.user,
        status='SUBMITTED'
    ).select_related(
        'assessment'
    ).order_by(
        'assessment_id',
        '-submitted_at'
    ).distinct(
        'assessment_id'
    )

    context = {
        'programmes': programmes,
        'latest_attempts': latest_attempts,
        'unlocked_programme_ids': unlocked_programme_ids,
    }

    return render(
        request,
        'dashboard.html',
        context
    )




def verify_email(request, token):
    signer = TimestampSigner()

    try:
        user_id = signer.unsign(
            token,
            max_age=60 * 60 * 24
        )

        print("TOKEN VALID!")
        print("USER ID:", user_id)

        user = User.objects.get(pk=user_id)

        profile = user.profile
        profile.email_verified = True
        profile.save()

        login(request, user)

        messages.success(
            request,
            'Your email has been successfully verified. Welcome to your learning journey!'
        )

        profile.refresh_from_db()
        print("EMAIL VERIFIED AFTER SAVING:", profile.email_verified)

        return redirect('post_verification_redirect')

    except SignatureExpired:
        print("ERROR: TOKEN EXPIRED")

    except BadSignature:
        print("ERROR: INVALID TOKEN SIGNATURE")

    except User.DoesNotExist:
        print("ERROR: USER DOES NOT EXIST")

    return render(request, 'email_verification_failed.html')



@login_required
def post_verification_redirect(request):
    profile = request.user.profile

    if profile.starting_level == 'INTERMEDIATE':

        placement_assessment = Assessment.objects.filter(
            purpose='PLACEMENT',
            programme__learning_level__name='Talib (Intermediate)',
            is_active=True
        ).first()

        if placement_assessment:
            return redirect(
                'assessment_detail',
                assessment_id=placement_assessment.id
            )

    return redirect('dashboard')



def send_verification_email(user):
    signer = TimestampSigner()

    token = signer.sign(user.pk)

    verification_url = (
        f"http://127.0.0.1:8000"
        f"{reverse('verify_email', kwargs={'token': token})}"
    )

    print("VERIFICATION URL:", verification_url)

    message = (
        f"Salam {user.first_name},\n\n"
        f"Please click the link below to verify your email:\n\n"
        f"{verification_url}\n\n"
        f"If you did not create this account, ignore this email."
    )

    email = EmailMessage(
        subject='Verify your email address',
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )

    email.content_subtype = 'plain'
    email.send()


@login_required
def email_verification_sent(request):
    return render(request, 'email_verification_sent.html')

@login_required
def email_verification_required(request):
    return render(request, 'email_verification_required.html')


# ---------------------------------------------------------------
# Learning Levels

def learning_levels(request):
    levels = LearningLevel.objects.filter(is_active=True)

    print("Levels retrieved:", levels.count())
    print("Levels:", list(levels))

    context = {'levels': levels}

    return render(
        request,
        'learning_levels.html',
        context
    )




@login_required
def programme_detail(request, programme_id):
    programme = get_object_or_404(
        Programme,
        id=programme_id,
        is_active=True
    )

    # Check whether the learner has access to this programme
    prerequisites = programme.prerequisites.all()

    if prerequisites.exists():

        passed_promotion_programme_ids = set(
            AssessmentAttempt.objects.filter(
                user=request.user,
                status='SUBMITTED',
                is_passed=True,
                assessment__purpose='PROMOTION'
            ).values_list(
                'assessment__programme_id',
                flat=True
            )
        )

        passed_placement_programme_ids = set(
            AssessmentAttempt.objects.filter(
                user=request.user,
                status='SUBMITTED',
                is_passed=True,
                attempt_type='PLACEMENT',
                assessment__purpose='PLACEMENT'
            ).values_list(
                'assessment__programme_id',
                flat=True
            )
        )

        all_prerequisites_passed = all(
            prerequisite.prerequisite_programme_id in passed_promotion_programme_ids
            for prerequisite in prerequisites
        ) or programme.id in passed_placement_programme_ids

        if not all_prerequisites_passed:
            return redirect('dashboard')

    subjects = programme.subjects.filter(
        is_active=True
    ).order_by('sequence')

    # Retrieve the active programme promotion assessment
    programme_assessment = programme.assessments.filter(
        is_active=True,
        purpose='PROMOTION'
    ).first()

    # Check whether the learner has passed the promotion assessment
    programme_assessment_passed = False

    if programme_assessment:
        programme_assessment_passed = AssessmentAttempt.objects.filter(
            user=request.user,
            assessment=programme_assessment,
            status='SUBMITTED',
            is_passed=True
        ).exists()

    # Retrieve the learner's completed lessons
    completed_lesson_ids = set(
        LessonAttempt.objects.filter(
            user=request.user,
            status=LessonAttempt.Status.COMPLETED,
            lesson__module__subject__programme=programme
        ).values_list(
            'lesson_id',
            flat=True
        )
    )

    # Retrieve module assessments passed by the learner
    passed_module_assessment_ids = set(
        AssessmentAttempt.objects.filter(
            user=request.user,
            status='SUBMITTED',
            is_passed=True,
            assessment__module__subject__programme=programme
        ).values_list(
            'assessment_id',
            flat=True
        )
    )

    # Retrieve subject assessments passed by the learner
    passed_subject_assessment_ids = set(
        AssessmentAttempt.objects.filter(
            user=request.user,
            status='SUBMITTED',
            is_passed=True,
            assessment__subject__programme=programme
        ).values_list(
            'assessment_id',
            flat=True
        )
    )

    previous_subject_completed = True

    for subject in subjects:

        subject_modules = subject.modules.filter(
            is_active=True
        )

        all_modules_completed = True

        for module in subject_modules:

            module_lessons = module.lessons.filter(
                is_active=True
            )

            lessons_completed = all(
                lesson.id in completed_lesson_ids
                for lesson in module_lessons
            )

            module_assessments = module.assessments.filter(
                is_active=True,
                purpose='STANDARD'
            )

            assessments_passed = all(
                assessment.id in passed_module_assessment_ids
                for assessment in module_assessments
            )

            if not (lessons_completed and assessments_passed):
                all_modules_completed = False
                break

        # Check the subject assessment
        subject_assessments = subject.assessments.filter(
            is_active=True,
            purpose='STANDARD'
        )

        subject_assessment_passed = all(
            assessment.id in passed_subject_assessment_ids
            for assessment in subject_assessments
        )

        subject.is_unlocked = previous_subject_completed

        subject.is_completed = (
            all_modules_completed and subject_assessment_passed
        )

        previous_subject_completed = subject.is_completed

    # Check whether all subjects in the programme are completed
    all_subjects_completed = all(
        subject.is_completed
        for subject in subjects
    )

    context = {
        'programme': programme,
        'subjects': subjects,
        'programme_assessment': programme_assessment,
        'all_subjects_completed': all_subjects_completed,
        'programme_assessment_passed': programme_assessment_passed,
    }

    return render(
        request,
        'programme_detail.html',
        context
    )






@login_required
def subject_detail(request, subject_id):
    subject = get_object_or_404(
        Subject,
        id=subject_id,
        is_active=True
    )

    # Find the previous active subject in this programme
    previous_subject = Subject.objects.filter(
        programme=subject.programme,
        sequence__lt=subject.sequence,
        is_active=True
    ).order_by('-sequence').first()

    if previous_subject:

        # Check whether all modules in the previous subject are completed
        previous_modules = previous_subject.modules.filter(
            is_active=True
        )

        previous_subject_completed = True

        for module in previous_modules:

            module_lessons = module.lessons.filter(
                is_active=True
            )

            completed_lesson_count = LessonAttempt.objects.filter(
                user=request.user,
                lesson__in=module_lessons,
                status=LessonAttempt.Status.COMPLETED
            ).values('lesson_id').distinct().count()

            all_lessons_completed = (
                completed_lesson_count == module_lessons.count()
            )

            module_assessments = module.assessments.filter(
                is_active=True,
                purpose='STANDARD'
            )

            passed_assessment_count = AssessmentAttempt.objects.filter(
                user=request.user,
                assessment__in=module_assessments,
                status='SUBMITTED',
                is_passed=True
            ).values('assessment_id').distinct().count()

            all_assessments_passed = (
                passed_assessment_count == module_assessments.count()
            )

            if not (all_lessons_completed and all_assessments_passed):
                previous_subject_completed = False
                break

        # Check whether the previous subject assessment has been passed
        previous_subject_assessments = previous_subject.assessments.filter(
            is_active=True,
            purpose='STANDARD'
        )

        passed_subject_assessment_count = AssessmentAttempt.objects.filter(
            user=request.user,
            assessment__in=previous_subject_assessments,
            status='SUBMITTED',
            is_passed=True
        ).values('assessment_id').distinct().count()

        all_subject_assessments_passed = (
            passed_subject_assessment_count == previous_subject_assessments.count()
        )

        previous_subject_completed = (
            previous_subject_completed and all_subject_assessments_passed
        )

        if not previous_subject_completed:
            return redirect(
                'programme_detail',
                programme_id=subject.programme.id
            )

    modules = subject.modules.filter(
        is_active=True
    ).order_by('sequence')

    # Retrieve active standard assessments belonging to this subject
    subject_assessments = subject.assessments.filter(
        is_active=True,
        purpose='STANDARD'
)

    # Retrieve the learner's completed lesson attempts
    completed_lesson_ids = set(
        LessonAttempt.objects.filter(
            user=request.user,
            status=LessonAttempt.Status.COMPLETED,
            lesson__module__subject=subject
        ).values_list(
            'lesson_id',
            flat=True
        )
    )

    # Retrieve assessments passed by the learner
    passed_assessment_ids = set(
        AssessmentAttempt.objects.filter(
            user=request.user,
            status='SUBMITTED',
            is_passed=True,
            assessment__module__subject=subject
        ).values_list(
            'assessment_id',
            flat=True
        )
    )

    # Retrieve subject assessments passed by the learner
    passed_subject_assessment_ids = set(
        AssessmentAttempt.objects.filter(
            user=request.user,
            status='SUBMITTED',
            is_passed=True,
            assessment__subject=subject
        ).values_list(
            'assessment_id',
            flat=True
        )
    )

    # Identify which subject assessments have been passed
    for assessment in subject_assessments:
        assessment.is_passed_by_user = (
            assessment.id in passed_subject_assessment_ids
        )

    # Determine which modules are unlocked
    previous_module_completed = True

    for module in modules:

        module_lessons = module.lessons.filter(
            is_active=True
        )

        all_lessons_completed = all(
            lesson.id in completed_lesson_ids
            for lesson in module_lessons
        )

        module_assessments = module.assessments.filter(
            is_active=True,
            purpose='STANDARD'
        )

        assessment_passed = all(
            assessment.id in passed_assessment_ids
            for assessment in module_assessments
        )

        module.is_unlocked = previous_module_completed

        module.is_completed = (
            all_lessons_completed and assessment_passed
        )

        previous_module_completed = module.is_completed


    # Check whether all active modules in this subject are completed
    all_modules_completed = all(
        module.is_completed
        for module in modules
    )

    context = {
        'subject': subject,
        'modules': modules,
        'subject_assessments': subject_assessments,
        'all_modules_completed': all_modules_completed,
    }

    return render(
        request,
        'subject_detail.html',
        context
    )





@login_required
def module_detail(request, module_id):
    module = get_object_or_404(
        Module,
        id=module_id,
        is_active=True
    )

    # Check whether the previous module has been completed
    previous_module = Module.objects.filter(
        subject=module.subject,
        sequence__lt=module.sequence,
        is_active=True
    ).order_by('-sequence').first()

    if previous_module:

        previous_lessons = previous_module.lessons.filter(
            is_active=True
        )

        completed_lesson_count = LessonAttempt.objects.filter(
            user=request.user,
            lesson__in=previous_lessons,
            status=LessonAttempt.Status.COMPLETED
        ).values('lesson_id').distinct().count()

        all_lessons_completed = (
            completed_lesson_count == previous_lessons.count()
        )

        previous_assessments = previous_module.assessments.filter(
            is_active=True,
            purpose='STANDARD'
        )

        passed_assessment_count = AssessmentAttempt.objects.filter(
            user=request.user,
            assessment__in=previous_assessments,
            status='SUBMITTED',
            is_passed=True
        ).values('assessment_id').distinct().count()

        all_assessments_passed = (
            passed_assessment_count == previous_assessments.count()
        )

        if not (all_lessons_completed and all_assessments_passed):
            return redirect(
                'subject_detail',
                subject_id=module.subject.id
            )

    lessons = module.lessons.filter(
        is_active=True
    ).order_by('sequence')

    assessments = module.assessments.filter(
        is_active=True,
        purpose='STANDARD'
    )

    # Retrieve the learner's lesson attempts
    lesson_attempts = LessonAttempt.objects.filter(
        user=request.user,
        lesson__module=module
    ).order_by('-started_at')

    # Keep only the latest attempt for each lesson
    latest_attempts = {}

    for attempt in lesson_attempts:
        if attempt.lesson_id not in latest_attempts:
            latest_attempts[attempt.lesson_id] = attempt

    # Attach attempts and determine lesson availability
    previous_lesson_completed = True

    for lesson in lessons:
        lesson.latest_attempt = latest_attempts.get(lesson.id)

        lesson.is_unlocked = previous_lesson_completed

        previous_lesson_completed = (
            lesson.latest_attempt is not None
            and lesson.latest_attempt.status == LessonAttempt.Status.COMPLETED
        )

    context = {
        'module': module,
        'lessons': lessons,
        'assessments': assessments,
        'latest_attempts': latest_attempts,
    }

    return render(
        request,
        'module_detail.html',
        context
    )






@login_required
def lesson_detail(request, lesson_id):

    lesson = get_object_or_404(
        Lesson,
        id=lesson_id,
        is_active=True
    )

    # Check whether the previous module has been completed
    previous_module = Module.objects.filter(
        subject=lesson.module.subject,
        sequence__lt=lesson.module.sequence,
        is_active=True
    ).order_by('-sequence').first()

    if previous_module:

        previous_lessons = previous_module.lessons.filter(
            is_active=True
        )

        completed_lesson_count = LessonAttempt.objects.filter(
            user=request.user,
            lesson__in=previous_lessons,
            status=LessonAttempt.Status.COMPLETED
        ).values('lesson_id').distinct().count()

        all_lessons_completed = (
            completed_lesson_count == previous_lessons.count()
        )

        previous_assessments = previous_module.assessments.filter(
            is_active=True,
            purpose='STANDARD'
        )

        passed_assessment_count = AssessmentAttempt.objects.filter(
            user=request.user,
            assessment__in=previous_assessments,
            status='SUBMITTED',
            is_passed=True
        ).values('assessment_id').distinct().count()

        all_assessments_passed = (
            passed_assessment_count == previous_assessments.count()
        )

        if not (all_lessons_completed and all_assessments_passed):
            return redirect(
                'subject_detail',
                subject_id=lesson.module.subject.id
            )

    # Check whether the previous lesson has been completed
    previous_lesson = Lesson.objects.filter(
        module=lesson.module,
        sequence__lt=lesson.sequence,
        is_active=True
    ).order_by('-sequence').first()

    if previous_lesson:

        previous_attempt = LessonAttempt.objects.filter(
            user=request.user,
            lesson=previous_lesson,
            status=LessonAttempt.Status.COMPLETED
        ).exists()

        if not previous_attempt:
            return redirect(
                'module_detail',
                module_id=lesson.module.id
            )

    # Look for an existing unfinished attempt
    attempt = LessonAttempt.objects.filter(
        user=request.user,
        lesson=lesson,
        status=LessonAttempt.Status.IN_PROGRESS
    ).first()

    # Create a new attempt if none exists
    if attempt is None:

        now = timezone.now()

        attempt = LessonAttempt.objects.create(
            user=request.user,
            lesson=lesson,
            status=LessonAttempt.Status.IN_PROGRESS,
            last_activity_at=now,
            expires_at=now + timedelta(hours=24),
        )


    # Ensure every content block has a state
    # This also fixes older attempts missing block states

    for block in lesson.content_blocks.all():

        LessonAttemptBlockState.objects.get_or_create(
            attempt=attempt,
            content_block=block
        )

        # Retrieve lesson content
        content_blocks = lesson.content_blocks.select_related(
            'question'
        ).prefetch_related(
            'question__answer_options'
        ).order_by('sequence')

        feedback_block_id = None
        is_correct = None
        explanation = None

    if request.method == 'POST':

        block_id = request.POST.get('block_id')
        option_id = request.POST.get('selected_option')

        block = get_object_or_404(
            lesson.content_blocks,
            id=block_id,
            block_type='QUESTION'
        )

        selected_option = get_object_or_404(
            AnswerOption,
            id=option_id,
            question=block.question
        )

        # Find the state for this question block
        block_state = get_object_or_404(
            LessonAttemptBlockState,
            attempt=attempt,
            content_block=block
        )

        # Check the answer
        is_correct = selected_option.is_correct

        # Count previous responses for this block
        response_number = LessonResponse.objects.filter(
            attempt=attempt,
            content_block=block
        ).count() + 1

        # Save the learner's response
        LessonResponse.objects.create(
            attempt=attempt,
            content_block=block,
            question=block.question,
            selected_option=selected_option,
            is_correct=is_correct,
            response_number=response_number,
        )

        # Update the block state
        block_state.last_answer_correct = is_correct

        if is_correct:

            block_state.is_completed = True
            block_state.needs_review = False
            block_state.review_order = None

        else:

            block_state.is_completed = False
            block_state.needs_review = True
            block_state.review_count += 1

            # Place the question at the end of the review queue
            existing_review_orders = (
                attempt.block_states
                .filter(needs_review=True)
                .exclude(content_block=block)
                .values_list('review_order', flat=True)
            )

            highest_order = max(
                [order for order in existing_review_orders if order is not None],
                default=0
            )

            block_state.review_order = highest_order + 1

        block_state.save()

        # Update attempt activity
        attempt.last_activity_at = timezone.now()
        attempt.save(update_fields=['last_activity_at'])

        feedback_block_id = block.id
        explanation = block.question.explanation
        is_correct = selected_option.is_correct


    # Retrieve all block states for this attempt
    block_states = attempt.block_states.select_related(
        'content_block'
    ).order_by(
        'content_block__sequence'
    )

    # Count required blocks
    required_blocks = lesson.content_blocks.filter(
        is_required=True,
        block_type = "QUESTION"
    ).count()

    # Count completed required blocks
    completed_blocks = block_states.filter(
        content_block__is_required=True,
        content_block__block_type='QUESTION',
        is_completed=True
    ).count()

    # Calculate progress
    progress_percentage = (
        (completed_blocks / required_blocks) * 100
        if required_blocks > 0 else 0
    )

    # Retrieve questions waiting for review
    review_blocks = block_states.filter(
        needs_review=True
    ).select_related(
        'content_block',
        'content_block__question'
    ).prefetch_related(
        'content_block__question__answer_options'
    ).order_by(
        'review_order'
    )

    # Check whether all required questions have been attempted
    attempted_blocks = block_states.filter(
        content_block__is_required=True,
        content_block__block_type='QUESTION',
        last_answer_correct__isnull=False
    ).count()

    if attempted_blocks == required_blocks and review_blocks.exists():
        attempt.current_phase = LessonAttempt.Phase.REVIEW
        attempt.save(update_fields=['current_phase'])

    elif attempted_blocks == required_blocks and not review_blocks.exists():
        attempt.status = LessonAttempt.Status.COMPLETED
        attempt.completed_at = timezone.now()
        attempt.save(update_fields=['status', 'completed_at'])   



    context = {
        'lesson': lesson,
        'content_blocks': content_blocks,
        'feedback_block_id': feedback_block_id,
        'is_correct': is_correct,
        'explanation': explanation,
        'attempt': attempt,
        'block_states': block_states,
        'required_blocks': required_blocks,
        'completed_blocks': completed_blocks,
        'progress_percentage': round(progress_percentage),
        'review_blocks': review_blocks,
    }

    return render(
        request,
        'lesson_detail.html',
        context
    )





@login_required
def assessment_detail(request, assessment_id):
    assessment = get_object_or_404(
        Assessment,
        id=assessment_id,
        is_active=True
    )

    # Restrict placement assessments to learners who selected Intermediate
    if assessment.purpose == 'PLACEMENT':

        if request.user.profile.starting_level != 'INTERMEDIATE':
            return redirect('dashboard')

        # Check whether the learner has already attempted this assessment
        existing_placement_attempt = AssessmentAttempt.objects.filter(
            user=request.user,
            assessment=assessment,
            attempt_type='PLACEMENT',
            status='SUBMITTED'
        ).exists()

        if existing_placement_attempt:
            return redirect('dashboard')

    # Restrict subject assessments until all modules are completed
    if assessment.subject:

        modules = assessment.subject.modules.filter(
            is_active=True
        )

        all_modules_completed = True

        for module in modules:

            module_lessons = module.lessons.filter(
                is_active=True
            )

            completed_lesson_count = LessonAttempt.objects.filter(
                user=request.user,
                lesson__in=module_lessons,
                status=LessonAttempt.Status.COMPLETED
            ).values('lesson_id').distinct().count()

            all_lessons_completed = (
                completed_lesson_count == module_lessons.count()
            )

            module_assessments = module.assessments.filter(
                is_active=True,
                purpose='STANDARD'
            )

            passed_assessment_count = AssessmentAttempt.objects.filter(
                user=request.user,
                assessment__in=module_assessments,
                status='SUBMITTED',
                is_passed=True
            ).values('assessment_id').distinct().count()

            all_assessments_passed = (
                passed_assessment_count == module_assessments.count()
            )

            if not (all_lessons_completed and all_assessments_passed):
                all_modules_completed = False
                break

        if not all_modules_completed:
            return redirect(
                'subject_detail',
                subject_id=assessment.subject.id
            )

    # Restrict programme promotion assessments until all subjects are completed
    if assessment.programme and assessment.purpose == 'PROMOTION':

        subjects = assessment.programme.subjects.filter(
            is_active=True
        )

        all_subjects_completed = True

        for subject in subjects:

            subject_modules = subject.modules.filter(
                is_active=True
            )

            for module in subject_modules:

                module_lessons = module.lessons.filter(
                    is_active=True
                )

                completed_lesson_count = LessonAttempt.objects.filter(
                    user=request.user,
                    lesson__in=module_lessons,
                    status=LessonAttempt.Status.COMPLETED
                ).values('lesson_id').distinct().count()

                if completed_lesson_count != module_lessons.count():
                    all_subjects_completed = False
                    break

                module_assessments = module.assessments.filter(
                    is_active=True,
                    purpose='STANDARD'
                )

                passed_module_assessment_count = AssessmentAttempt.objects.filter(
                    user=request.user,
                    assessment__in=module_assessments,
                    status='SUBMITTED',
                    is_passed=True
                ).values('assessment_id').distinct().count()

                if passed_module_assessment_count != module_assessments.count():
                    all_subjects_completed = False
                    break

            if not all_subjects_completed:
                break

            subject_assessments = subject.assessments.filter(
                is_active=True,
                purpose='STANDARD'
            )

            passed_subject_assessment_count = AssessmentAttempt.objects.filter(
                user=request.user,
                assessment__in=subject_assessments,
                status='SUBMITTED',
                is_passed=True
            ).values('assessment_id').distinct().count()

            if passed_subject_assessment_count != subject_assessments.count():
                all_subjects_completed = False
                break

        if not all_subjects_completed:
            return redirect(
                'programme_detail',
                programme_id=assessment.programme.id
            )

    assessment_questions = (
        assessment.assessment_questions
        .select_related('question')
        .prefetch_related('question__answer_options')
        .order_by('sequence')
    )

    result = None

    if request.method == 'POST':

        total_points = 0
        earned_points = 0
        question_results = []
        responses_to_save = []

        # Count the total available points
        for assessment_question in assessment_questions:

            question = assessment_question.question
            points = assessment_question.points

            total_points += points

            selected_option_id = request.POST.get(
                f'question_{question.id}'
            )

            selected_option = None

            if selected_option_id:
                selected_option = get_object_or_404(
                    question.answer_options,
                    id=selected_option_id
                )

            is_correct = (
                selected_option is not None
                and selected_option.is_correct
            )

            points_awarded = points if is_correct else 0

            earned_points += points_awarded

            question_results.append({
                'question': question,
                'selected_option': selected_option,
                'is_correct': is_correct,
                'explanation': question.explanation,
            })

            responses_to_save.append({
                'question': question,
                'selected_option': selected_option,
                'is_correct': is_correct,
                'points_awarded': points_awarded,
            })

        percentage = (
            (earned_points / total_points) * 100
            if total_points > 0 else 0
        )

        is_passed = percentage >= assessment.passing_score

        # Save the attempt and its answers together
        try:
            with transaction.atomic():

                attempt_type = (
                    'PLACEMENT'
                    if assessment.purpose == 'PLACEMENT'
                    else 'REGULAR'
                )

                # Check again immediately before saving
                if attempt_type == 'PLACEMENT':
                    existing_attempt = AssessmentAttempt.objects.filter(
                        user=request.user,
                        assessment=assessment,
                        attempt_type='PLACEMENT',
                        status='SUBMITTED'
                    ).exists()

                    if existing_attempt:
                        return redirect('dashboard')

                attempt_number = (
                    AssessmentAttempt.objects.filter(
                        user=request.user,
                        assessment=assessment,
                        attempt_type=attempt_type
                    ).count() + 1
                )

                attempt = AssessmentAttempt.objects.create(
                    user=request.user,
                    assessment=assessment,
                    attempt_type=attempt_type,
                    attempt_number=attempt_number,
                    status='SUBMITTED',
                    score=percentage,
                    is_passed=is_passed,
                    submitted_at=timezone.now(),
                )

                for response in responses_to_save:

                    AssessmentResponse.objects.create(
                        attempt=attempt,
                        question=response['question'],
                        selected_option=response['selected_option'],
                        is_correct=response['is_correct'],
                        points_awarded=response['points_awarded'],
                    )

        except IntegrityError:

            if assessment.purpose == 'PLACEMENT':
                return redirect('dashboard')

            raise

        result = {
            'earned_points': earned_points,
            'total_points': total_points,
            'percentage': round(percentage, 2),
            'is_passed': is_passed,
            'question_results': question_results,
        }


        # Route learners after completing the placement assessment
        if assessment.purpose == 'PLACEMENT':

            if is_passed:
                return redirect(
                    'programme_detail',
                    programme_id=assessment.programme.id
                )

            return redirect('dashboard')

    context = {
        'assessment': assessment,
        'assessment_questions': assessment_questions,
        'result': result,
    }

    return render(
        request,
        'assessment_detail.html',
        context
    )




@login_required
def assessment_history(request):

    attempts = AssessmentAttempt.objects.filter(
        user=request.user,
        status='SUBMITTED'
    ).select_related(
        'assessment'
    ).order_by(
        '-submitted_at'
    )

    context = {
        'attempts': attempts,
    }

    return render(
        request,
        'assessment_history.html',
        context
    )