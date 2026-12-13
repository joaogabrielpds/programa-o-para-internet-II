from django.contrib import messages
from django.contrib.auth import login, get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .forms import UserEditForm, ProfileEditForm, UserRegistrationForm
from .models import Profile, Contact
from actions.utils import create_action
from actions.models import Action

User = get_user_model()


def register(request):
    if request.method == "POST":
        user_form = UserRegistrationForm(request.POST)

        if user_form.is_valid():
            new_user = user_form.save()

        
            # Register account creation activity
            create_action(new_user, "has created an account")

            # Log in the new user
            login(request, new_user)

            return render(request, "account/register_done.html", {"new_user": new_user})
    else:
        user_form = UserRegistrationForm()

    return render(request, "account/register.html", {"user_form": user_form})


@login_required
def dashboard(request):
    # Display all actions by default
    actions = Action.objects.exclude(user=request.user)

    following_ids = request.user.following.values_list("id", flat=True)

    # If user is following others, retrieve only their actions
    if following_ids:
        actions = actions.filter(user_id__in=following_ids)

    actions = actions.select_related("user", "user__profile").prefetch_related(
        "target"
    )[:10]

    return render(
        request, "account/dashboard.html", {"section": "dashboard", "actions": actions}
    )


@login_required
def edit(request):
    profile, created = Profile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        user_form = UserEditForm(instance=request.user, data=request.POST)

        profile_form = ProfileEditForm(
            instance=profile, data=request.POST, files=request.FILES
        )

        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()

            messages.success(request, "Profile updated successfully")
        else:
            messages.error(request, "Error updating your profile")

    else:
        user_form = UserEditForm(instance=request.user)
        profile_form = ProfileEditForm(instance=profile)

    return render(
        request,
        "account/edit.html",
        {"user_form": user_form, "profile_form": profile_form},
    )


@login_required
def user_list(request):
    users = User.objects.filter(is_active=True)

    return render(
        request, "account/user/list.html", {"section": "people", "users": users}
    )


@login_required
def user_detail(request, username):
    user = get_object_or_404(User, username=username, is_active=True)

    return render(
        request, "account/user/detail.html", {"section": "people", "user": user}
    )


@login_required
@require_POST
def user_follow(request):
    user_id = request.POST.get("id")
    action = request.POST.get("action")

    if user_id and action:
        try:
            user = User.objects.get(id=user_id)

            if action == "follow":
                Contact.objects.get_or_create(user_from=request.user, user_to=user)

                # Register following activity
                create_action(request.user, "is following", user)
            else:
                Contact.objects.filter(user_from=request.user, user_to=user).delete()

            return JsonResponse({"status": "ok"})

        except User.DoesNotExist:
            pass

    return JsonResponse({"status": "error"})
