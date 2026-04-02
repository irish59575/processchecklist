from django.contrib import admin
from .models import Client, Template, TemplateSection, TemplateStep, Deployment, DeploymentStep


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)


class TemplateSectionInline(admin.TabularInline):
    model = TemplateSection
    extra = 1
    fields = ('title', 'order')


class TemplateStepInline(admin.TabularInline):
    model = TemplateStep
    extra = 1
    fields = (
        'section',
        'order',
        'title',
        'instructions',
        'requires_notes',
        'requires_file',
    )


@admin.register(Template)
class TemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'client', 'status', 'created_by', 'created_at')
    list_filter = ('client', 'status')
    search_fields = ('name', 'description')
    inlines = [TemplateSectionInline, TemplateStepInline]


@admin.register(Deployment)
class DeploymentAdmin(admin.ModelAdmin):
    list_display = ('device_name', 'client', 'asset_tag', 'template', 'assigned_to', 'status', 'created_at')
    list_filter = ('client', 'status', 'template')
    search_fields = ('device_name', 'asset_tag', 'serial_number')


@admin.register(DeploymentStep)
class DeploymentStepAdmin(admin.ModelAdmin):
    list_display = ('deployment', 'order', 'title', 'is_completed', 'completed_by', 'completed_at')
    list_filter = ('is_completed',)