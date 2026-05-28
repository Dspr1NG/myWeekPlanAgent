from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class Anchor(BaseModel):
    id: str = Field(..., min_length=1)
    kind: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)
    required: bool
    source: str | None = None
    location: str | None = None
    same_as: str | None = None
    category: str | None = None
    label: str | None = None
    near: str | None = None
    meal_type: str | None = None
    keywords: list[str] = Field(default_factory=list)


class TimeWindow(BaseModel):
    start: str | None = None
    end: str | None = None
    duration_minutes: int = Field(..., gt=0)


class TimeConstraint(BaseModel):
    raw_text: str = Field(..., min_length=1)
    date: str | None = None
    resolution: str = Field(..., min_length=1)
    window: TimeWindow


class ChildParticipant(BaseModel):
    age: int = Field(..., ge=0, le=17)


class ParticipantsConstraint(BaseModel):
    adults: int = Field(..., ge=0)
    children: list[ChildParticipant] = Field(default_factory=list)


class TravelConstraint(BaseModel):
    distance_preference: str = Field(..., min_length=1)
    max_one_way_minutes: int = Field(..., gt=0)
    return_required: bool


class ActivityConstraint(BaseModel):
    child_friendly: bool
    preferred_intensity: str = Field(..., min_length=1)


class MealConstraint(BaseModel):
    required: bool
    meal_type: str = Field(..., min_length=1)
    child_friendly: bool


class PlanConstraints(BaseModel):
    city: str = Field(..., min_length=1)
    time: TimeConstraint
    participants: ParticipantsConstraint
    travel: TravelConstraint
    activity: ActivityConstraint
    meal: MealConstraint


class PlanDefaults(BaseModel):
    start_time: str = Field(..., min_length=1)
    activity_duration_minutes: int = Field(..., gt=0)
    meal_duration_minutes: int = Field(..., gt=0)
    buffer_minutes_per_leg: int = Field(..., ge=0)
    activity_search_radius_meters: int = Field(..., gt=0)
    meal_search_radius_meters: int = Field(..., gt=0)


class AnchorGraph(BaseModel):
    intent: str = Field(..., min_length=1)
    plan_mode: str = Field(..., min_length=1)
    anchors: list[Anchor] = Field(..., min_length=1)
    constraints: PlanConstraints
    defaults: PlanDefaults
    missing_fields: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_required_anchor_ids(self) -> "AnchorGraph":
        anchors_by_id = {anchor.id: anchor for anchor in self.anchors}
        required_ids = {"origin", "return", "activity", "dinner"}
        missing_ids = sorted(required_ids - anchors_by_id.keys())
        if missing_ids:
            raise ValueError(f"missing required anchors: {', '.join(missing_ids)}")

        origin = anchors_by_id["origin"]
        if origin.location is None or not origin.location.strip():
            raise ValueError("origin anchor must contain location")

        dinner = anchors_by_id["dinner"]
        if dinner.near != "activity":
            raise ValueError("dinner anchor must depend on activity via near='activity'")

        activity = anchors_by_id["activity"]
        if activity.category != "family_activity":
            raise ValueError("activity anchor category must be family_activity for TASK-005")

        if dinner.category != "restaurant":
            raise ValueError("dinner anchor category must be restaurant for TASK-005")

        if not self.assumptions:
            raise ValueError("assumptions must not be empty")

        return self


class ParseAnchorRequest(BaseModel):
    query: str = Field(..., min_length=1)
    origin_location: str = Field(..., min_length=1)
    city: str = Field(..., min_length=1)


class ParseAnchorResponse(BaseModel):
    ok: bool
    anchor_graph: AnchorGraph
    model: str
    provider: str
