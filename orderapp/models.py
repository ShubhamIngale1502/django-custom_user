from django.db import models
from customuserapp.models import NewUser


class Product(models.Model):
    id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=50)
    price = models.FloatField()
    product_img = models.ImageField(upload_to='photos',blank=True,null=True)
    gst = models.FloatField()
    total = models.FloatField(null=True,blank=True)

    def __str__(self) -> str:
        return self.name
            
class OrderInfo(models.Model):
    id = models.AutoField(primary_key=True)
    date = models.DateField()
    user = models.ForeignKey(NewUser,on_delete = models.CASCADE)
    sub_total = models.FloatField(null=True,blank=True)
    gst_amount = models.FloatField(null=True,blank=True)
    total = models.FloatField(null=True,blank=True)

    def __str__(self) -> str:
        return f'Order {self.id}'
    
class OrderItemInfo(models.Model):
    id = models.AutoField(primary_key=True)
    order = models.ForeignKey(OrderInfo, on_delete=models.CASCADE,related_name='order_details')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    sub_total  = models.FloatField(null=True,blank=True)
    gst_amount = models.FloatField(null=True,blank=True)
    total = models.IntegerField(null=True,blank=True)

    def __str__(self) -> str:
        return f'{self.order.id} -- {self.id} -- {self.product.name}'
    
    def save(self, *args,**kwargs):
        self.sub_total = self.product.price * self.quantity
        self.gst_amount = self.sub_total * 0.05
        self.total = self.sub_total + self.gst_amount

        super(OrderItemInfo,self).save(*args,**kwargs)


class Transaction(models.Model):
    STATUS_CHOICES = [
        ('PENDING','PENDING'),
        ('PAID','PAID'),
        ('COMPLETED','COMPLETED'),
        ('CANCELLED','CANCELLED')
    ]
    order = models.ForeignKey(OrderInfo, on_delete=models.CASCADE,related_name='transaction')
    transaction_id = models.CharField(max_length=50,unique=True, blank=True, null=True)
    amount = models.FloatField()
    currency = models.CharField(max_length=46, default='INR')
    status = models.CharField(max_length=45,choices=STATUS_CHOICES,default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True) 
    razorpay_order_id = models.CharField(max_length=150,blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=150,blank=True, null=True)
    razorpay_payment_signature =  models.CharField(max_length=150,blank=True, null=True)

    def __str__(self):
        return f"Transaction {self.transaction_id} - {self.status}"


    






