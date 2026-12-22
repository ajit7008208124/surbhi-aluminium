from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0001_initial')]

    operations = [
        migrations.AddField(
            model_name='inquiry',
            name='is_read',
            field=models.BooleanField(db_index=True, default=False),
        ),
    ]