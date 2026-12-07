from django.db import migrations, models
import careers.storage
class Migration(migrations.Migration):
    dependencies = [('careers', '0003_careerposition')]
    operations = [migrations.AlterField(model_name='careerapplication', name='cv', field=models.FileField(upload_to='career_cvs/', storage=careers.storage.PrivateCVStorage()))]
