from django.shortcuts import render,redirect
from django.contrib.auth import login,logout,authenticate
# from django.contrib.auth.forms import UserCreationForm
from .forms import UserForm,UserProfileForm
from .models import NewUser
from django.shortcuts import render, redirect
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.core.mail import send_mail
from django.contrib import messages
from .models import NewUser
from django.urls import reverse
from django.template.loader import render_to_string
from django.contrib.auth.hashers import make_password, check_password

def register_view(request):
    template_name = 'customuserapp/register.html'
    form = UserForm()
    if request.method == 'POST':
        form = UserForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            print("TTTTT",user.username)
            user.username = user.email
            user.set_password(form.cleaned_data['password'])
            user.save()
            return redirect('login')
    context = {'form':form}
    return render(request,template_name,context)

def show_view(request):
    template_name = 'customuserapp/show.html'
    data = NewUser.objects.all()
    context = {'data': data}
    return render(request,template_name,context)


def login_view(request):
    template_name = 'customuserapp/login.html'
    if request.method == 'POST':
        email = request.POST.get('email')
        print("email", email)
        password = request.POST.get('password')
        print(password) 
        user = authenticate(email=email, password=password) 
        print(user) 
        if user:
            login(request, user)
            return redirect('show')
        else:
            messages.error(request, 'Invalid email or password.')  
    return render(request, template_name)

def logout_view(request):
    logout(request)
    return redirect('login')


def recreate_password(request):
    template_name = 'customuserapp/reset_password.html'
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = NewUser.objects.get(email=email)
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            reset_url = request.build_absolute_uri(
                reverse('password_reset_confirm', kwargs={'uidb64': uid, 'token': token})
            )
            print('Reset URL:', reset_url)  
            
           
            subject = 'Password Reset Request'
            message = render_to_string('customuserapp/password_reset_email.html', {
                'reset_url': reset_url,
                'user': user,
            })

            send_mail(
                subject=subject,
                message="",
                from_email='shubhamingale1502@gmail.com', 
                recipient_list=[user.email],
                html_message=message
            )

            messages.success(request, 'Password reset link has been sent to your email.')
            return redirect('password_reset_done')
        except NewUser.DoesNotExist:
            messages.error(request, 'No account found with this email.')

    return render(request, template_name)

def recreate_password_confirm_view(request, uidb64, token):
    template_name = 'customuserapp/password_reset_confirm.html'
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = NewUser.objects.get(pk=uid)
    except (NewUser.DoesNotExist, TypeError, ValueError):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')

            if new_password == confirm_password:
                user.set_password(new_password)
                user.save()
                print('RRRRR',user.password)
                test_user = authenticate(email=user.email, password=new_password)
                print('pppppp',test_user)
                if test_user is not None:
                    messages.success(request, 'Password reset successful.')
                    return redirect('password_reset_complete')
                else:
                    messages.error(request, 'Password reset failed. Please try again.')
            else:
                messages.error(request, 'Passwords do not match.')
    else:
        messages.error(request, 'Invalid or expired token.')

    return render(request, template_name)

def recreate_password_done_view(request):
    template_name = 'customuserapp/password_reset_done.html'
    return render(request, template_name)

def password_reset_complete_view(request):
    template_name = 'customuserapp/password_reset_complete.html'
    return render(request, template_name)

def edit_profile(request):
    template_name = 'customuserapp/edit_profile.html'
    user = request.user and user.isauthenticated
    if request.method == 'POST':
        form = UserProfileForm(request.POST,request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile Has Been Updated Successfully')
            return redirect('profile_view')
        else:
            messages.error(request, 'please check the error')
    else:
        form = UserProfileForm(instance=user)
        return render(request,template_name,{'form': form})
    
def view_profile(request):
    template_name = 'customuserapp/view_profile.html'
    user = request.user
    context = {'user': user}
    return render(request,template_name,context)

        



                



