"""Заполнить slug у существующих фестивалей (ПР10)."""

from django.db import migrations
from django.utils.text import slugify
from unidecode import unidecode


def populate_festival_slugs(apps, schema_editor):
    """Сформировать URL-идентификатор для каждой существующей записи."""
    Festival = apps.get_model("festivals", "Festival")
    for festival in Festival.objects.all().order_by("pk"):
        base_slug = slugify(unidecode(festival.name)) or "festival"
        festival.slug = f"{base_slug}-{festival.pk}"
        festival.save(update_fields=["slug"])


class Migration(migrations.Migration):

    dependencies = [
        ("festivals", "0002_festival_is_large_festival_slug"),
    ]

    operations = [
        migrations.RunPython(
            populate_festival_slugs,
            migrations.RunPython.noop,
        ),
    ]
