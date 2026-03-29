from django.urls import path
from .views import (ShowOrderView,Delete_Order_View, AddOrder,Order_Detail_view,
                    UpdateOrder,Invoice_View,
                PaymentCancelledView,PaymentSuccessView,paypal_ipn,
                Cerate_Order_View_Razorpay, RazorpayVerifyView)


urlpatterns = [
    path('create/',AddOrder.as_view(),name='add'),
    path('show_order/',ShowOrderView.as_view(),name='show_order'),
    # path('products/<int:order_id>/',Order_Detail_view.as_view(),name = 'product'),
    path('payment-success/', PaymentSuccessView.as_view(), name='payment_success'),
    path('payment-cancelled/', PaymentCancelledView.as_view(), name='payment_cancelled'),
    path('paypal-ipn/', paypal_ipn, name='paypal_ipn'),
    path('update_order/<int:order_id>/',UpdateOrder.as_view(),name='update'),
    path('delete_order/<int:pk>/',Delete_Order_View.as_view(),name='delete'),
    path('invoice/<int:pk>/', Invoice_View.as_view(),name='invoice'),
    path('products/<int:order_id>/', Cerate_Order_View_Razorpay.as_view(), name='product'),
    path('verify-payment/', RazorpayVerifyView.as_view(), name='verify_payment'),
    # path('qr-pay/<int:order_id>/', RazorpayQRPaymentView.as_view(), name='qr_pay'),
]