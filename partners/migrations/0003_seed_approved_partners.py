from django.db import migrations


def seed_partners(apps, schema_editor):
    Partner = apps.get_model("partners", "Partner")
    partners = (
        ("African Union", "international", "partners/partner-african-union.jpg", "https://au.int/", 1),
        ("USAID", "international", "partners/partner-usaid.jpg", "https://www.usaid.gov/", 2),
        ("Kenya Red Cross", "humanitarian", "partners/partner-kenya-red-cross.jpg", "https://www.redcross.or.ke/", 3),
        ("UNICEF", "humanitarian", "partners/partner-unicef.jpg", "https://www.unicef.org/", 4),
    )
    for name, category, logo, website_url, display_order in partners:
        Partner.objects.get_or_create(
            organization_name=name,
            defaults={
                "slug": name.lower().replace(" ", "-"),
                "logo": logo,
                "description": "Approved partner listing. Specific shared activities are published only after confirmation.",
                "website_url": website_url,
                "category": category,
                "is_approved": True,
                "display_order": display_order,
            },
        )


class Migration(migrations.Migration):
    dependencies = [("partners", "0002_partnerinquiry")]
    operations = [migrations.RunPython(seed_partners, migrations.RunPython.noop)]
