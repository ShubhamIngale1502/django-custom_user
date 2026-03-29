from celery import shared_task
from django.core.mail import send_mail
from .models import OrderInfo, OrderItemInfo
from customuserapp.models import NewUser
from django.conf import settings
from orderapp.celery_app import Celery
import redis
import json
import math
import sys


rediscon = redis.StrictRedis(host='localhost', port=6379, db=0)

@shared_task
def send_order_confirmation_email(order_id, user_id):
    try:
        user = NewUser.objects.get(id=user_id)
        user_email = user.email
        order = OrderInfo.objects.get(id=order_id)
        
        subject = f"Order Confirmation - Order #{order.id}"
        message = f"Thank you for your order! Your order number is {order.id}.\n\n"

        order_details = OrderItemInfo.objects.filter(order=order)
        
        for item in order_details:
            message += f"- {item.product.name} x{item.quantity} @ {item.product.price} each\n"
        
        message += f"\nSubtotal: ${order.sub_total:.2f}\n"
        message += f"GST (5%): ${order.gst_amount:.2f}\n"
        message += f"Total: ${order.total:.2f}\n\n"
        message += "Tank you!!!"
        
        email_from = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user_email]
        
        send_mail(subject, message, email_from, recipient_list)
        return f"Email sent to {user_email} for order {order_id}"
    
    except NewUser.DoesNotExist:
        return f"User with ID {user_id} does not exist"
    except OrderInfo.DoesNotExist:
        return f"Order with ID {order_id} does not exist"
    
@shared_task
def send_promotional_email():
    users = NewUser.objects.all()
    for user in users:
        subject = "Exclusive Offers Just for You!"
        message = "Check out our latest products and exclusive discounts!"
        email_from = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user.email]
        
        send_mail(subject, message, email_from, recipient_list)
    
    return "Promotional emails sent to all users."


def fetch_task_metadata_by_task_id():
    task_keys = rediscon.keys("celery-task-meta-*")
    if not task_keys:
        print("No task metadata keys found.")
        return []

    task_metadata_list = []

    for task_key in task_keys:
       
        decoded_key = task_key.decode("utf-8")

       
        task_metadata_raw = rediscon.get(decoded_key)
        if task_metadata_raw:
            try:
               
                task_metadata = json.loads(task_metadata_raw.decode("utf-8"))
                task_id = task_metadata.get("task_id")

                
                if task_id:
                    task_id_key = f"celery-task-meta-{task_id}"
                    print("sssss",task_id_key)
                    task_id_metadata_raw = rediscon.get(task_id_key)
                    print("sssss",task_id_metadata_raw)
                    if task_id_metadata_raw:
                        task_id_metadata = json.loads(task_id_metadata_raw.decode("utf-8"))
                        task_metadata_list.append({
                            "task_id": task_id,
                            "status": task_id_metadata.get("status", "UNKNOWN"),
                            "args": task_id_metadata.get("args", []),
                            "kwargs": task_id_metadata.get("kwargs", {}),
                            "result": task_id_metadata.get("result", "No result available"),
                            "traceback": task_id_metadata.get("traceback"),
                            "date_done": task_id_metadata.get("date_done", "N/A"),
                        })
                    else:
                        print(f"No metadata found for task_id: {task_id}")
                else:
                    print(f"No task_id found in metadata for key: {decoded_key}")
            except json.JSONDecodeError:
                print(f"Error decoding metadata for key: {decoded_key}")
        else:
            print(f"No metadata found for key: {decoded_key}")

    return task_metadata_list



tasks = fetch_task_metadata_by_task_id()
if tasks:
    for task in tasks:
        print(json.dumps(task, indent=4))
else:
    print("No task metadata available.")

@shared_task
def send_payment_success_email(order_id, user_id):
    try:
        user = NewUser.objects.get(id=user_id)
        order = OrderInfo.objects.get(id=order_id)

        subject = f"Payment Successful - Order #{order.id}"
        message = f"""
Hi {user.name},

Your payment for Order #{order.id} was successful.

Thank you for shopping with us!

Order Total: ₹{order.total}

You will receive another email once your order is shipped.

Regards,
Electronic Store
"""
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
        return f"Success email sent to {user.email}"

    except Exception as e:
        return f"Error sending success email: {str(e)}"


@shared_task
def send_payment_failed_email(order_id, user_id):
    try:
        user = NewUser.objects.get(id=user_id)
        order = OrderInfo.objects.get(id=order_id)

        subject = f"Payment Failed - Order #{order.id}"
        message = f"""
Hi {user.name},

We noticed that your payment for Order #{order.id} has failed.

If this was a mistake or you wish to retry, please visit your order page and complete the payment.

Order Total: ₹{order.total}

Let us know if you need help.

Regards,
Electronic Store
"""
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
        return f"Failure email sent to {user.email}"

    except Exception as e:
        return f"Error sending failure email: {str(e)}"
