from django.conf import settings
from django.db import models


class Client(models.Model):
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Template(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('archived', 'Archived'),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='templates'
    )
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='templates_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['client__name', 'name']

    def __str__(self):
        return f"{self.client.name} - {self.name}"


class TemplateSection(models.Model):
    template = models.ForeignKey(
        Template,
        on_delete=models.CASCADE,
        related_name='sections'
    )
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.template.name} - {self.title}"


class TemplateStep(models.Model):
    template = models.ForeignKey(
        Template,
        on_delete=models.CASCADE,
        related_name='steps'
    )
    section = models.ForeignKey(
        TemplateSection,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='steps'
    )
    order = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=255)
    instructions = models.TextField(blank=True)
    requires_notes = models.BooleanField(default=False)
    requires_file = models.BooleanField(default=False)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.order}. {self.title}"


class Deployment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='deployments'
    )
    template = models.ForeignKey(
        Template,
        on_delete=models.PROTECT,
        related_name='deployments'
    )
    device_name = models.CharField(max_length=200)
    asset_tag = models.CharField(max_length=100)
    serial_number = models.CharField(max_length=100, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deployments_assigned'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='deployments_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.client.name} - {self.device_name} ({self.asset_tag})"

    @property
    def total_steps(self):
        return self.steps.count()

    @property
    def completed_steps(self):
        return self.steps.filter(is_completed=True).count()

    @property
    def progress_percent(self):
        total = self.total_steps
        if total == 0:
            return 0
        return round((self.completed_steps / total) * 100)


class DeploymentStep(models.Model):
    deployment = models.ForeignKey(
        Deployment,
        on_delete=models.CASCADE,
        related_name='steps'
    )
    template_step = models.ForeignKey(
        TemplateStep,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deployment_steps'
    )
    section_title = models.CharField(max_length=200, blank=True)
    order = models.PositiveIntegerField(default=1)
    title = models.CharField(max_length=255)
    instructions = models.TextField(blank=True)
    requires_notes = models.BooleanField(default=False)
    requires_file = models.BooleanField(default=False)

    is_completed = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    evidence_file = models.FileField(upload_to='evidence/', blank=True, null=True)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='completed_deployment_steps'
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"{self.deployment.device_name} - {self.title}"