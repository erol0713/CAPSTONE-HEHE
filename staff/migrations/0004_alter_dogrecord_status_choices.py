from django.db import migrations, models


def _populate_status_from_requests(apps, schema_editor):
    DogRecord = apps.get_model("staff", "DogRecord")
    AdoptionRequest = apps.get_model("user", "AdoptionRequest")
    ReclaimRequest = apps.get_model("user", "ReclaimRequest")

    adopted_dog_ids = AdoptionRequest.objects.filter(status="approved").values_list("dog_id", flat=True)
    reclaimed_dog_ids = ReclaimRequest.objects.filter(status="approved").values_list("dog_id", flat=True)

    if adopted_dog_ids:
        DogRecord.objects.filter(id__in=adopted_dog_ids).update(status="adopted")
    if reclaimed_dog_ids:
        DogRecord.objects.filter(id__in=reclaimed_dog_ids).update(status="reclaimed")


class Migration(migrations.Migration):

    dependencies = [
        ("staff", "0003_alter_dogrecord_status_capturerecord"),
    ]

    operations = [
        migrations.AlterField(
            model_name="dogrecord",
            name="status",
            field=models.CharField(
                choices=[
                    ("available", "Available"),
                    ("reclaim", "Reclaim (owner priority)"),
                    ("adopted", "Adopted"),
                    ("reclaimed", "Reclaimed"),
                ],
                default="available",
                max_length=20,
            ),
        ),
        migrations.RunPython(_populate_status_from_requests, migrations.RunPython.noop),
    ]
