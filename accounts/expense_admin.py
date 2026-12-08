from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django import forms
from .expense_models import OfficeExpense, ChatFAQ
from .expense_views import can_view, can_edit
from .management_views import role

class ExpenseForm(forms.ModelForm):
    receipt = forms.FileField(required=False,widget=forms.FileInput,validators=OfficeExpense._meta.get_field('receipt').validators)
    class Meta:
        model=OfficeExpense
        exclude=('recorded_by',)

@admin.register(OfficeExpense)
class ExpenseAdmin(admin.ModelAdmin):
    form=ExpenseForm
    list_display=('date','category','recipient','amount','recorded_by')
    list_filter=('date','category','payment_method')
    search_fields=('description','recipient','payment_reference')
    readonly_fields=('reference','recorded_by','created_at','updated_at','receipt_download')
    def receipt_download(self,obj):
        if obj.pk and obj.receipt: return format_html('<a href="{}">Download receipt</a>',reverse('accounts:expense_receipt',args=[obj.pk]))
        return 'No receipt'
    def get_exclude(self,request,obj=None):
        return () if can_edit(request.user) else ('receipt',)
    def get_readonly_fields(self,request,obj=None):
        return self.readonly_fields if can_edit(request.user) else self.readonly_fields + ('date','category','description','amount','recipient','payment_method','payment_reference')
    def get_form(self,request,obj=None,**kwargs):
        form=super().get_form(request,obj,**kwargs)
        if not can_edit(request.user): form.base_fields.pop('receipt',None)
        return form
    def has_module_permission(self,request): return can_view(request.user)
    def has_view_permission(self,request,obj=None): return can_view(request.user)
    def has_add_permission(self,request): return can_edit(request.user)
    def has_change_permission(self,request,obj=None): return can_edit(request.user)
    def has_delete_permission(self,request,obj=None): return request.user.is_active and request.user.is_staff and request.user.is_superuser
    def save_model(self,request,obj,form,change):
        if not change: obj.recorded_by=request.user
        super().save_model(request,obj,form,change)
    def get_actions(self,request):
        actions=super().get_actions(request); actions.pop('delete_selected',None); return actions

@admin.register(ChatFAQ)
class ChatFAQAdmin(admin.ModelAdmin):
    list_display=('question','active')
    search_fields=('question','keywords','answer')
    def has_module_permission(self,request): return role(request.user,'Customer Care') or role(request.user,'General Manager')
    def has_view_permission(self,request,obj=None): return self.has_module_permission(request)
    def has_add_permission(self,request): return self.has_module_permission(request)
    def has_change_permission(self,request,obj=None): return self.has_module_permission(request)
    def has_delete_permission(self,request,obj=None): return role(request.user,'General Manager')
