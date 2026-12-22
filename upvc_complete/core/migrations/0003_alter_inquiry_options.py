from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [('core', '0002_inquiry_is_read')]

    operations = [
        migrations.AlterModelOptions(
            name='inquiry',
            options={'verbose_name': 'enquiry', 'verbose_name_plural': 'enquiries'},
        ),
    ]