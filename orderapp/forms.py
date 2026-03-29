from django import forms
from django.forms import inlineformset_factory, BaseInlineFormSet
from .models import Product,OrderInfo, OrderItemInfo
from customuserapp.models import NewUser

class CustomBaseFormSet(BaseInlineFormSet):
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        for form in self.forms:
            form.user = self.user
            if hasattr(form, 'make_readonly'):
                form.make_readonly()

class OrderForm(forms.ModelForm):

    user = forms.ModelChoiceField(
        queryset=NewUser.objects.all(),
        widget=forms.Select(attrs={'class':'form-control'}),
        required=True
    )
    
    
    date = forms.DateField(widget=forms.DateInput(attrs={'class':'form-control', 'type':'date'}))

    class Meta:
        model = OrderInfo
        fields = ['date','user']
        # exclude = ['id']
        # fields = '__all__'
          
    
class OrderItemForm(forms.ModelForm):
    product = forms.ModelChoiceField(
        queryset=Product.objects.filter(),
        widget=forms.Select(attrs={'class':'form-control'}),
        required=True
    )
    quantity = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class':'form-control'}),
        required=True
    )
    class Meta:
        model = OrderItemInfo
        fields = ['product','quantity']
        # fields = '__all__'
        # exclude = ['id']

OrderItemFormset = inlineformset_factory(
                                    OrderInfo,
                                    OrderItemInfo, 
                                    form=OrderItemForm, 
                                    formset=CustomBaseFormSet,
                                    min_num=1,
                                    extra=20,
                                    max_num=50, 
                                    can_delete=True,
                                    fk_name='order')

class OrderDetailsFormset(OrderItemFormset):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.empty_permitted = True

