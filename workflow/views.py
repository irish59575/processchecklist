import csv
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.forms import modelformset_factory
from django.utils import timezone
from .models import Client
from .models import Deployment, DeploymentStep, Template
from .forms import DeploymentCreateForm, DeploymentStepUpdateForm


# -----------------------
# DASHBOARD
# -----------------------
@login_required
def dashboard(request):
    selected_client = request.GET.get('client', '')
    report_type = request.GET.get('type', 'deployments')
    status_filter = request.GET.get('status', '')

    # FIX: convert once here
    selected_client_id = int(selected_client) if selected_client else None

    clients = Client.objects.filter(is_active=True).order_by('name')

    deployments_qs = Deployment.objects.select_related(
        'client', 'template', 'assigned_to'
    ).order_by('-created_at')

    templates_qs = Template.objects.select_related(
        'client', 'created_by'
    ).order_by('-created_at')

    if selected_client_id:
        deployments_qs = deployments_qs.filter(client_id=selected_client_id)
        templates_qs = templates_qs.filter(client_id=selected_client_id)

    filtered_deployments = deployments_qs
    filtered_templates = templates_qs

    if report_type == 'deployments' and status_filter:
        filtered_deployments = filtered_deployments.filter(status=status_filter)

    if report_type == 'templates' and status_filter:
        filtered_templates = filtered_templates.filter(status=status_filter)

    context = {
        'clients': clients,
        'selected_client': selected_client,
        'selected_client_id': selected_client_id,   # ✅ IMPORTANT
        'total_deployments': deployments_qs.count(),
        'pending_deployments': deployments_qs.filter(status='pending').count(),
        'in_progress_deployments': deployments_qs.filter(status='in_progress').count(),
        'completed_deployments': deployments_qs.filter(status='completed').count(),
        'total_templates': templates_qs.count(),
        'active_templates': templates_qs.filter(status='active').count(),
        'report_type': report_type,
        'status_filter': status_filter,
        'deployments': filtered_deployments[:20],
        'templates': filtered_templates[:20],
    }

    return render(request, 'workflow/dashboard.html', context)


# -----------------------
# DEPLOYMENT LIST
# -----------------------
@login_required
def deployment_list(request):
    selected_client = request.GET.get('client', '')
    status_filter = request.GET.get('status', '')
    selected_client_id = int(selected_client) if selected_client else None

    clients = Client.objects.filter(is_active=True).order_by('name')

    deployments = Deployment.objects.select_related(
        'client', 'template', 'assigned_to'
    ).order_by('-created_at')

    if selected_client_id:
        deployments = deployments.filter(client_id=selected_client_id)

    if status_filter:
        deployments = deployments.filter(status=status_filter)

    return render(request, 'workflow/deployment_list.html', {
        'deployments': deployments,
        'clients': clients,
        'selected_client': selected_client,
        'selected_client_id': selected_client_id,
        'status_filter': status_filter,
    })
# -----------------------
# CREATE DEPLOYMENT
# -----------------------
@login_required
def deployment_create(request):
    if request.method == 'POST':
        form = DeploymentCreateForm(request.POST)
        if form.is_valid():
            deployment = form.save(commit=False)
            deployment.created_by = request.user

            # force template and client consistency
            deployment.client = deployment.template.client
            deployment.status = 'pending'
            deployment.save()

            template_steps = deployment.template.steps.select_related('section').all().order_by('order', 'id')

            deployment_steps = []
            for step in template_steps:
                deployment_steps.append(
                    DeploymentStep(
                        deployment=deployment,
                        template_step=step,
                        section_title=step.section.title if step.section else '',
                        order=step.order,
                        title=step.title,
                        instructions=step.instructions,
                        requires_notes=step.requires_notes,
                        requires_file=step.requires_file,
                    )
                )

            DeploymentStep.objects.bulk_create(deployment_steps)

            if deployment.steps.exists():
                deployment.status = 'in_progress'
                deployment.save(update_fields=['status'])

            return redirect('deployment_detail', deployment_id=deployment.id)
    else:
        form = DeploymentCreateForm()

    return render(request, 'workflow/deployment_form.html', {
        'form': form,
    })

# -----------------------
# DEPLOYMENT DETAIL (INLINE EDIT)
# -----------------------
@login_required
def deployment_detail(request, deployment_id):
    deployment = get_object_or_404(
        Deployment.objects.select_related('template', 'assigned_to', 'created_by'),
        id=deployment_id
    )

    StepFormSet = modelformset_factory(
        DeploymentStep,
        fields=('is_completed', 'notes', 'evidence_file'),
        extra=0
    )

    queryset = deployment.steps.all().order_by('order', 'id')

    if request.method == 'POST':
        formset = StepFormSet(request.POST, request.FILES, queryset=queryset)

        if formset.is_valid():
            instances = formset.save(commit=False)

            for step in instances:
                if step.is_completed:
                    if not step.completed_at:
                        step.completed_by = request.user
                        step.completed_at = timezone.now()
                else:
                    step.completed_by = None
                    step.completed_at = None

                step.save()

            # update deployment status
            if deployment.completed_steps == 0:
                deployment.status = 'pending'
                deployment.completed_at = None
            elif deployment.completed_steps == deployment.total_steps:
                deployment.status = 'completed'
                deployment.completed_at = timezone.now()
            else:
                deployment.status = 'in_progress'
                deployment.completed_at = None

            deployment.save(update_fields=['status', 'completed_at'])

            return redirect('deployment_detail', deployment_id=deployment.id)
    else:
        formset = StepFormSet(queryset=queryset)

    return render(request, 'workflow/deployment_detail.html', {
        'deployment': deployment,
        'formset': formset,
        'steps': queryset,
        'current_path': request.path,
    })


@login_required
def template_list(request):
    selected_client = request.GET.get('client', '')
    status_filter = request.GET.get('status', '')

    clients = Client.objects.filter(is_active=True).order_by('name')

    templates = Template.objects.select_related('client', 'created_by').order_by('-created_at')

    if selected_client:
        templates = templates.filter(client_id=selected_client)

    if status_filter:
        templates = templates.filter(status=status_filter)

    return render(request, 'workflow/template_list.html', {
        'templates': templates,
        'clients': clients,
        'selected_client': selected_client,
        'status_filter': status_filter,
    })


@login_required
def export_templates_csv(request):
    status_filter = request.GET.get('status', '')

    templates = Template.objects.select_related('created_by').order_by('-created_at')

    if status_filter:
        templates = templates.filter(status=status_filter)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="templates.csv"'

    writer = csv.writer(response)
    writer.writerow(['Name', 'Description', 'Status', 'Created By', 'Created At'])

    for template in templates:
        writer.writerow([
            template.name,
            template.description,
            template.get_status_display(),
            str(template.created_by) if template.created_by else '',
            template.created_at.strftime('%Y-%m-%d %H:%M'),
        ])

    return response
@login_required
def export_deployments_csv(request):
    selected_client = request.GET.get('client', '')
    status_filter = request.GET.get('status', '')

    deployments = Deployment.objects.select_related(
        'client',
        'template',
        'assigned_to'
    ).order_by('-created_at')

    if selected_client:
        deployments = deployments.filter(client_id=selected_client)

    if status_filter:
        deployments = deployments.filter(status=status_filter)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="deployments.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Client',
        'Device Name',
        'Asset Tag',
        'Serial Number',
        'Template',
        'Assigned To',
        'Status',
        'Progress Percent',
        'Created At',
    ])

    for deployment in deployments:
        writer.writerow([
            deployment.client.name,
            deployment.device_name,
            deployment.asset_tag,
            deployment.serial_number,
            deployment.template.name,
            str(deployment.assigned_to) if deployment.assigned_to else '',
            deployment.get_status_display(),
            deployment.progress_percent,
            deployment.created_at.strftime('%Y-%m-%d %H:%M'),
        ])

    return response

# -----------------------
# UPDATE SINGLE STEP (LEGACY)
# -----------------------
@login_required
def update_step(request, step_id):
    step = get_object_or_404(DeploymentStep, id=step_id)
    deployment = step.deployment

    if request.method == 'POST':
        form = DeploymentStepUpdateForm(request.POST, request.FILES, instance=step)
        if form.is_valid():
            step = form.save(commit=False)

            if step.is_completed:
                step.completed_by = request.user
                step.completed_at = timezone.now()
            else:
                step.completed_by = None
                step.completed_at = None

            step.save()

            if deployment.completed_steps == deployment.total_steps:
                deployment.status = 'completed'
                deployment.completed_at = timezone.now()
            else:
                deployment.status = 'in_progress'

            deployment.save()

            return redirect('deployment_detail', deployment_id=deployment.id)
    else:
        form = DeploymentStepUpdateForm(instance=step)

    return render(request, 'workflow/step_update.html', {
        'form': form,
        'step': step,
        'deployment': deployment,
    })