from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('accounts','0008_documents'), ('admin','0003_logentry_add_action_flag_choices'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='ExpenseAuditArchive', fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('archived_at',models.DateTimeField(auto_now_add=True)),('log',models.OneToOneField(on_delete=django.db.models.deletion.PROTECT,to='admin.logentry')),('archived_by',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL))])]
