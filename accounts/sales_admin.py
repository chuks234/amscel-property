from django.contrib import admin
from django.db import transaction
from django.core.exceptions import PermissionDenied
from .models import SalesLead, SalesFollowup
from .management_views import role

class FollowupInline(admin.TabularInline):
    model = SalesFollowup
    fields = ('notes','author','created_at')
    readonly_fields = ('author','created_at')
    extra = 1
    can_delete = True
    def has_change_permission(self,request,obj=None): return False
    def has_add_permission(self,request,obj=None): return role(request.user,'Sales Officer')
    def has_view_permission(self,request,obj=None): return role(request.user,'Sales Officer') or role(request.user,'General Manager')
    def has_delete_permission(self,request,obj=None): return role(request.user,'General Manager')

@admin.register(SalesLead)
class SalesLeadAdmin(admin.ModelAdmin):
    list_display = ('name','property','owner','status','created_at')
    list_filter = ('status',)
    search_fields = ('name','email','phone')
    inlines = [FollowupInline]
    def get_queryset(self,request):
        qs=super().get_queryset(request)
        if role(request.user,'General Manager'): return qs
        return qs.filter(owner=request.user) if role(request.user,'Sales Officer') else qs.none()
    def has_module_permission(self,request): return role(request.user,'Sales Officer') or role(request.user,'General Manager')
    def has_view_permission(self,request,obj=None): return role(request.user,'General Manager') or (role(request.user,'Sales Officer') and (obj is None or obj.owner_id==request.user.pk))
    def has_add_permission(self,request): return role(request.user,'Sales Officer')
    def has_change_permission(self,request,obj=None): return role(request.user,'General Manager') or (role(request.user,'Sales Officer') and (obj is None or obj.owner_id==request.user.pk))
    def has_delete_permission(self,request,obj=None): return role(request.user,'General Manager')
    def get_form(self,request,obj=None,**kwargs):
        base=super().get_form(request,obj,**kwargs)
        class LeadForm(base):
            def clean_status(self):
                from django import forms
                status=self.cleaned_data['status']
                if not role(request.user,'General Manager') and (status=='closed' or (obj and obj.status=='closed')):
                    raise forms.ValidationError('Only the CEO can close a sale or edit a closed lead.')
                return status
        return LeadForm
    def get_readonly_fields(self,request,obj=None): return ('created_at',) if role(request.user,'General Manager') else ('owner','created_at')
    @transaction.atomic
    def save_model(self,request,obj,form,change):
        if change and not role(request.user,'General Manager') and not SalesLead.objects.select_for_update().filter(pk=obj.pk,owner=request.user).exists(): raise PermissionDenied
        if not self.has_change_permission(request,obj if change else None): raise PermissionDenied
        if not role(request.user,'General Manager'): obj.owner=request.user
        super().save_model(request,obj,form,change)
    def save_formset(self,request,form,formset,change):
        instances = formset.save(commit=False)
        for deleted in formset.deleted_objects:
            if not role(request.user,'General Manager'): raise PermissionDenied
            deleted.delete()
        for obj in instances:
            if obj.pk: raise PermissionDenied
            obj.author=request.user; obj.save()
        formset.save_m2m()

@admin.register(SalesFollowup)
class SalesFollowupAdmin(admin.ModelAdmin):
    list_display = ('lead','author','created_at')
    readonly_fields = ('lead','author','notes','created_at')
    def has_module_permission(self,request): return role(request.user,'General Manager')
    def has_view_permission(self,request,obj=None): return self.has_module_permission(request)
    def has_add_permission(self,request): return False
    def has_change_permission(self,request,obj=None): return False
    def has_delete_permission(self,request,obj=None): return self.has_module_permission(request)
