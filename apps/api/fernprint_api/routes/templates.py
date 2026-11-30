from fastapi import APIRouter, HTTPException

from fernprint_api.schemas import TemplateDetail, TemplateSummary
from fernprint_api.template_store import get_builtin_templates, get_template

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get("", response_model=list[TemplateSummary])
async def list_templates() -> list[TemplateSummary]:
    out: list[TemplateSummary] = []
    for tpl in get_builtin_templates().values():
        out.append(
            TemplateSummary(
                id=tpl.id,
                name=tpl.name,
                description=tpl.description,
                category=tpl.category,
                tags=tpl.tags,
                template_version=tpl.template_version,
                thumbnail_url=f"/api/v1/artifacts/template-preview/{tpl.id}.png",
            )
        )
    return sorted(out, key=lambda t: t.id)


@router.get("/{template_id}", response_model=TemplateDetail)
async def get_template_detail(template_id: str) -> TemplateDetail:
    tpl = get_template(template_id)
    if tpl is None:
        raise HTTPException(404, "template not found")
    fields = [f.model_dump(mode="json") for f in tpl.fields]
    return TemplateDetail(
        id=tpl.id,
        name=tpl.name,
        description=tpl.description,
        category=tpl.category,
        tags=tpl.tags,
        template_version=tpl.template_version,
        fields=fields,
        sample_data=tpl.sample_data,
        styles=tpl.styles,
    )