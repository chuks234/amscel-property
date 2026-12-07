from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings
class Migration(migrations.Migration):
    dependencies = [('accounts','0004_monthlypayroll_payrollentry_and_more'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='StaffAssessment', fields=[('id',models.BigAutoField(primary_key=True,serialize=False,auto_created=True,verbose_name='ID')),('date',models.DateField()),('rating',models.PositiveSmallIntegerField(choices=[(i,str(i)) for i in range(1,6)])),('comments',models.TextField()),('created_at',models.DateTimeField(auto_now_add=True)),('staff',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='accounts.staffprofile')),('assessor',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL))])]
