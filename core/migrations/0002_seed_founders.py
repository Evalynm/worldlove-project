from django.db import migrations


def seed_founders(apps, schema_editor):
    Founder = apps.get_model("core", "Founder")
    founders = (
        ("Wong Xiaping", "China", "CEO & Co-founder", "founders/founder-wong-xiaping.jpg", 1),
        ("Michael Franklin", "Canada", "Co-founder & Head of Technical Support", "founders/founder-michael-franklin.jpg", 2),
        ("Esther Wairimu", "Kenya", "Co-founder & Head of Finance", "founders/founder-esther-wairimu.jpg", 3),
    )
    for name, country, position, photograph, display_order in founders:
        Founder.objects.get_or_create(
            name=name,
            defaults={
                "country": country,
                "position": position,
                "photograph": photograph,
                "biography": "",
                "social_links": {},
                "is_published": True,
                "display_order": display_order,
            },
        )


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunPython(seed_founders, migrations.RunPython.noop)]
