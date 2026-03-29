from django.shortcuts import render,redirect,get_object_or_404
from .models import Product, OrderInfo,OrderItemInfo,Transaction
from .forms import OrderForm, OrderDetailsFormset
from customuserapp.models import NewUser
from django.views import View
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
# from .task import send_order_confirmation_email
from django.http import HttpResponse
from django.template.loader import get_template
from xhtml2pdf import pisa
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.urls import reverse
import paypalrestsdk
import requests
from urllib.parse import parse_qs
import razorpay
from django.http import JsonResponse, HttpResponseBadRequest
import hmac
from requests.auth import HTTPBasicAuth
import hashlib
from .task import send_payment_success_email, send_payment_failed_email
# import redis
# redis_client = redis.StrictRedis(host='localhost', port=6379, db=0)



class AddOrder(View):
    template_name = 'orderapp/order.html'

    def get(self, request, *args, **kwargs):
        form = OrderForm()
        order_details = OrderDetailsFormset()
        return render(request, self.template_name, {'form':form,'order_details':order_details})
    
    def post(self, request, *args, **kwargs):
        form = OrderForm(request.POST)
        order_details = OrderDetailsFormset(request.POST)
        if form.is_valid() and order_details.is_valid():
            order_instance = form.save()

            formset_order = order_details.save(commit=False)

            sub_total = 0

            for obj in formset_order:
                # print("kkkkkkkkkkkkkkkkkkk")
                obj.order = order_instance
                obj.save()
                # print("ssssssssssssssss")
                sub_total += (obj.quantity * obj.product.price)
            gst_rate = 0.05  
            gst_amount = sub_total * gst_rate
            total_amount = sub_total + gst_amount
            # print(total_amount)
            order_instance.sub_total = sub_total
            order_instance.gst_amount = gst_amount  
            order_instance.total = total_amount
            order_instance.save()
            # send_order_confirmation_email.delay(order_instance.id, order_instance.user.id)
            return redirect('show_order')  
        return render(request, self.template_name, {'form':form, 'order_details':order_details})
        
        

class ShowOrderView(View):
    template_name = 'orderapp/show_order.html' 

    def get(self, request, *args, **kwargs):
        
        orders = OrderInfo.objects.all()  

        return render(request, self.template_name, {'orders': orders})
    


class UpdateOrder(View):
    template_name = 'orderapp/order_update.html'

    def get(self, request, order_id, *args, **kwargs):
        order_instance = get_object_or_404(OrderInfo, id=order_id)
        form = OrderForm(instance=order_instance)
        order_details = OrderDetailsFormset(instance=order_instance)
        return render(request, self.template_name, {'form': form, 'order_details': order_details})
    
    def post(self, request, order_id, *args, **kwargs):
        order_instance = get_object_or_404(OrderInfo, id=order_id)
        form = OrderForm(request.POST, instance=order_instance)
        order_details = OrderDetailsFormset(request.POST, instance=order_instance)

        if form.is_valid() and order_details.is_valid():
            order_instance = form.save()
            sub_total = 0 

            for order_detail_form in order_details:
                if order_detail_form.cleaned_data.get('DELETE'):
                    if order_detail_form.instance.pk:
                        order_detail_form.instance.delete()
                    continue

                if 'product' in order_detail_form.cleaned_data and order_detail_form.cleaned_data['product']:
                    order_detail = order_detail_form.save(commit=False)
                    order_detail.order = order_instance

                    item_sub_total = order_detail.quantity * order_detail.product.price
                    item_gst_amount = item_sub_total * 0.05  
                    item_total_amount = item_sub_total + item_gst_amount

                    order_detail.sub_total = item_sub_total
                    order_detail.gst_amount = item_gst_amount
                    order_detail.total = item_total_amount
                    order_detail.save()  

                    sub_total += item_sub_total

            gst_rate = 0.05
            gst_amount = sub_total * gst_rate
            total_amount = sub_total + gst_amount

            order_instance.sub_total = sub_total
            order_instance.gst_amount = gst_amount
            order_instance.total = total_amount
            order_instance.save()

            return redirect('show_order')

        return render(request, self.template_name, {'form': form, 'order_details': order_details})


class Delete_Order_View(View):
    template_name = 'orderapp/delete_order.html'
    def get(self,request,pk):
        order = OrderInfo.objects.get(pk=pk)
        context = {'order':order}
        return render(request, self.template_name, context)
    def post(self,request,pk):
        order = OrderInfo.objects.get(pk=pk)
        order.delete()
        return redirect('show_order')



def render_to_pdf(template_src, context_dict={}):
    template = get_template(template_src)
    html = template.render(context_dict)
    response = HttpResponse(content_type='application/pdf')
    pdf = pisa.CreatePDF(html, dest=response)
    if not pdf.err:
        return response
    return None



class Invoice_View(View):
    def get(self, request, pk):
        order = OrderInfo.objects.get(pk=pk)
        order_items = OrderItemInfo.objects.filter(order=order)
        order.sub_total = sum(item.sub_total for item in order_items)
        order.gst_amount = sum(item.gst_amount for item in order_items)
        order.total = order.sub_total + order.gst_amount

        context = {
            'order': order,
            'order_items': order_items,
            'is_pdf': request.GET.get("download") == "pdf"  
        }

        if request.GET.get("download") == "pdf":
            pdf = render_to_pdf('orderapp/invoice.html', context)
            if pdf:
                response = HttpResponse(pdf, content_type='application/pdf')
                filename = f"Invoice_{order.id}.pdf"
                content = f"attachment; filename={filename}"
                response['Content-Disposition'] = content
                return response
        return render(request, 'orderapp/invoice.html', context)
    


def get_inr_to_usd_rate():
    try:
        api_url = "https://open.er-api.com/v6/latest/INR"
        response = requests.get(api_url)
        response.raise_for_status()
        data = response.json()
        usd_rate = data.get('rates', {}).get('USD')
        if not usd_rate:
            raise ValueError("USD rate not found in API response")
        return usd_rate
    except Exception as e:
        print(f"Error fetching conversion rate: {str(e)}")
        return None



def set_express_checkout(request, order):
    url = "https://api-3t.sandbox.paypal.com/nvp"

    return_url = request.build_absolute_uri(reverse('payment_success'))
    cancel_url = request.build_absolute_uri(reverse('payment_cancelled'))

    try:
        inr_to_usd_rate = get_inr_to_usd_rate()
        if not inr_to_usd_rate:
            raise Exception("Could not fetch conversion rate.")
        amount_in_usd = round(order.total * inr_to_usd_rate, 2)
    except Exception as e:
        return HttpResponse(f"Error converting currency: {str(e)}", status=500)

    payload = {
        "USER": "sb-o7xii34587892_api1.business.example.com",
        "PWD": "JTTNYLEVZ3TWZF2Q",
        "SIGNATURE": "AI1jgYOHg.2A6JcdeicuHRlcPgdYApBHItLV8Gis2KyNBH5ZfwVuOaDI",
        "METHOD": "SetExpressCheckout",
        "VERSION": "204",
        "PAYMENTREQUEST_0_PAYMENTACTION": "Sale",
        "PAYMENTREQUEST_0_AMT": "{:.2f}".format(amount_in_usd),
        "PAYMENTREQUEST_0_CURRENCYCODE": "USD",
        "RETURNURL": return_url,
        "CANCELURL": cancel_url
    }

    response = requests.post(url, data=payload)
    if response.status_code == 200:
        response_data = parse_qs(response.text)
        token = response_data.get("TOKEN", [None])[0]
        if token:
            approval_url = f"https://www.sandbox.paypal.com/cgi-bin/webscr?cmd=_express-checkout&token={token}"
            return approval_url
        else:
            raise Exception("Token not found in the response.")
    else:
        raise Exception(f"Failed to call PayPal API: {response.text}")



def create_paypal_payment(request, order):
    return set_express_checkout(request, order)



def paypal_ipn(request):
    if request.method == 'POST':
        data = request.POST.dict()
        data['cmd'] = '_notify-validate'

        response = requests.post(settings.PAYPAL_IPN_VERIFY_URL, data=data)
        if response.text == "VERIFIED":
            transaction_id = data.get('txn_id')
            invoice_id = data.get('invoice')
            payment_status = data.get('payment_status')

            if data.get('receiver_email') != settings.PAYPAL_RECEIVER_EMAIL:
                return HttpResponse('Invalid receiver email', status=400)

            try:
                transaction = Transaction.objects.filter(order__id=invoice_id).first()
                if not transaction:
                    return HttpResponse('Transaction not found', status=404)

                if payment_status == 'Completed':
                    transaction.status = 'COMPLETED'
                elif payment_status == 'Pending':
                    transaction.status = 'PENDING'
                elif payment_status == 'Failed':
                    transaction.status = 'CANCELLED'

                transaction.transaction_id = transaction_id
                transaction.save()

                return HttpResponse('OK', status=200)
            except Exception as e:
                return HttpResponse(f"Error updating transaction: {str(e)}", status=500)
        else:
            return HttpResponse('Invalid IPN', status=400)

    return HttpResponse('Invalid request', status=400)



class Order_Detail_view(View):
    template_name = 'orderapp/product.html'

    def get(self, request, order_id):
        try:
            order = OrderInfo.objects.get(id=order_id)
        except OrderInfo.DoesNotExist:
            return HttpResponse("Order not found", status=404)

        transaction, created = Transaction.objects.get_or_create(
            order=order,
            defaults={
                'amount': order.total,
                'currency': 'USD',
                'status': 'PENDING'
            }
        )

        try:
            approval_url = create_paypal_payment(request, order)
        except Exception as e:
            return HttpResponse(f"Error creating PayPal payment: {str(e)}", status=500)

        request.session['order_id'] = order.id
        context = {
            'order': order,
            'transaction': transaction,
            'approval_url': approval_url,
            'is_paid': transaction.status == 'COMPLETED'
        }

        return render(request, self.template_name, context)



class PaymentSuccessView(View):
    template_name = 'orderapp/success.html'

    def get(self, request):
        order_id = request.session.get('order_id')
        context = {'order_id': order_id}
        return render(request, self.template_name, context)



class PaymentCancelledView(View):
    template_name = 'orderapp/cancelled.html'

    def get(self, request):
        order_id = request.session.get('order_id')
        context = {'order_id': order_id}
        return render(request, self.template_name, context)



# razorpay_client = razorpay.Client(
#     auth=(settings.RAZORPAY_KEY_ID,settings.RAZORPAY_KEY_SECRET)
# )
# print('KKK',razorpay_client)

class Cerate_Order_View_Razorpay(View):
    template_name = 'orderapp/product.html'

    def get(self, request, order_id):
        try:
            order = OrderInfo.objects.get(id=order_id)
            print('AAAAAA',order)
        except OrderInfo.DoesNotExist:
            return HttpResponse("Order not found", status=404)
        amount_paise = int(float(order.total) * 100)
        transaction, created = Transaction.objects.get_or_create(
            order=order,
            defaults={
                'amount': order.total,
                'currency': 'INR',
                'status': 'PENDING'
            }
        )
        print('ZZ', transaction, created)
        try:
            razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            print('QQQQ',razorpay_client)
            razorpay_order = razorpay_client.order.create({
                'amount': amount_paise,
                'currency': 'INR',
                'receipt': f'order_rcptid_{order.id}',
                'payment_capture': 1  
            })
            print('TTTTT',razorpay_order)
            transaction.razorpay_order_id = razorpay_order['id']
            # transaction.razorpay_order_id = transaction['id']
            transaction.save()

        except Exception as e:
            return HttpResponse(f"Error creating Razorpay order: {str(e)}", status=500)
        request.session['order_id'] = order.id
        

        context = {
            'order': order,
            'transaction': transaction,
            'razorpay_order_id': razorpay_order['id'],
            'razorpay_key_id': settings.RAZORPAY_KEY_ID,
            "amount": amount_paise,
            'is_paid': transaction.status in ['PAID', 'COMPLETED']
        }
        
        return render(request, self.template_name, context)

# class RazorpayQRPaymentView(View):
#     template_name = 'orderapp/qr_payment.html'
#     def get(self, request, order_id):
#         order = get_object_or_404(OrderInfo, id=order_id)

#         amount_paise = int(order.total * 100)
#         payload = {
#             "type": "upi_qr",
#             "name": f"Order #{order.id}",
#             "usage": "single_use",
#             "fixed_amount": True,
#             "payment_amount": amount_paise,
#             "description": f"Payment for order #{order.id}"
#         }

#         try:
#             response = requests.post(
#                 "https://api.razorpay.com/v1/qr_codes",
#                 auth=HTTPBasicAuth(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
#                 json=payload
#             )
#             data = response.json()

#             if response.status_code == 200 or response.status_code == 201:
#                 # Save transaction
#                 transaction, created = Transaction.objects.get_or_create(
#                     order=order,
#                     defaults={
#                         'amount': order.total,
#                         'currency': 'INR',
#                         'status': 'PENDING'
#                     }
#                 )
#                 transaction.gateway_order_id = data['id']
#                 transaction.save()

#                 context = {
#                     'order': order,
#                     'qr_code_url': data['image_url'],
#                     'payment_status': transaction.status
#                 }
#                 return render(request, self.template_name, context)
#             else:
#                 return HttpResponse(f"Razorpay QR Code Error: {data.get('error', {}).get('description')}", status=400)

#         except Exception as e:
#             return HttpResponse(f"Error generating QR Code: {e}", status=500)



# class RazorpayVerifyView(View):
#     def post(self, request):
#         data = json.loads(request.body)
#         # data = request.POST
#         print('data',data)
#         try:
#             razorpay_order_id = data.get('razorpay_order_id')
#             print('QQQQQQQQQQQQQq',razorpay_order_id)
#             razorpay_payment_id = data.get('razorpay_payment_id')
#             print('razorpay_payment_id',razorpay_payment_id)
#             razorpay_signature = data.get('razorpay_signature')
#             print('razorpay_signature',razorpay_signature)

#             if not (razorpay_order_id and razorpay_payment_id and razorpay_signature):
#                 return JsonResponse({'status': 'Missing payment data'}, status=400)

            
#             generated_signature = hmac.new(
#                 key=bytes(settings.RAZORPAY_KEY_SECRET, 'utf-8'),
#                 msg=bytes(f"{razorpay_order_id}|{razorpay_payment_id}", 'utf-8'),
#                 digestmod=hashlib.sha256
#             ).hexdigest()
#             print('ZZZZZZ',generated_signature)

#             if generated_signature == razorpay_signature:
#                 transaction = Transaction.objects.get(razorpay_order_id=razorpay_order_id)
#                 transaction.razorpay_payment_id = razorpay_payment_id
#                 transaction.razorpay_payment_signature = razorpay_signature
#                 transaction.transaction_id = razorpay_payment_id 
#                 transaction.status = 'PAID'
#                 transaction.save()

#                 return JsonResponse({'status': 'Payment verified successfully'})
#             else:
#                 print('Signature mismatch')
#                 print('Expected:', generated_signature)
#                 print('Received:', razorpay_signature)
#                 return JsonResponse({'status': 'Invalid signature'})

#         except Transaction.DoesNotExist:
#             return JsonResponse({'error': 'Transaction not found'})
#         except Exception as e:
#             return JsonResponse({'error': str(e)})

class RazorpayVerifyView(View):
    def post(self, request):
        try:
            razorpay_order_id = request.POST.get('razorpay_order_id')
            razorpay_payment_id = request.POST.get('razorpay_payment_id')
            razorpay_signature = request.POST.get('razorpay_signature')

            if not (razorpay_order_id and razorpay_payment_id and razorpay_signature):
                return JsonResponse({'status': 'Missing payment data'}, status=400)

            generated_signature = hmac.new(
                key=bytes(settings.RAZORPAY_KEY_SECRET, 'utf-8'),
                msg=bytes(f"{razorpay_order_id}|{razorpay_payment_id}", 'utf-8'),
                digestmod=hashlib.sha256
            ).hexdigest()

            transaction = Transaction.objects.get(razorpay_order_id=razorpay_order_id)
            order = transaction.order
            user = order.user

            if generated_signature == razorpay_signature:
                transaction.razorpay_payment_id = razorpay_payment_id
                transaction.razorpay_payment_signature = razorpay_signature
                transaction.transaction_id = razorpay_payment_id
                transaction.status = 'COMPLETED'
                transaction.save()
                send_payment_success_email.delay(order.id, user.id)

                return JsonResponse({'status': 'Payment verified successfully'})
            else:
                transaction.status = 'CANCELLED'
                transaction.save()
                send_payment_failed_email.delay(order.id, user.id)

                return JsonResponse({'status': 'Invalid signature'})

        except Transaction.DoesNotExist:
            return JsonResponse({'error': 'Transaction not found'})
        except Exception as e:
            return JsonResponse({'error': str(e)})
