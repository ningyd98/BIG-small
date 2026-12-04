"""Durable Workbench initial-frame capture evidence with no route or skill authority."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from cloud_edge_robot_arm.repositories.event_autonomy.visual_owner import digest

Sha256 = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Identifier = Annotated[str, StringConstraints(min_length=1, max_length=256)]


class _CaptureEvidence(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class InitialFrameCaptureOrigin(_CaptureEvidence):
    task_id: Identifier
    bootstrap_id: Sha256
    original_plan_hash: Sha256
    initial_checkpoint_hash: Sha256
    prior_publication_hash: Sha256
    original_observation_sha256: Sha256
    original_acquisition_id: Identifier
    original_frame_id: Identifier
    camera_source_sha256: Sha256
    raw_identity_sha256: Sha256
    capture_window_id: Identifier
    lower_age_ns: Annotated[int, Field(gt=5_000_000_000)]
    upper_age_ns: int

    @model_validator(mode="after")
    def ordered_age(self) -> Self:
        if self.upper_age_ns < self.lower_age_ns:
            raise ValueError("capture source age bounds are reversed")
        return self

    @property
    def claim_id(self) -> str:
        return digest(
            [
                "visual.workbench.initial-frame-capture.v1",
                self.task_id,
                self.bootstrap_id,
                self.original_plan_hash,
                self.initial_checkpoint_hash,
            ]
        )


class InitialFrameCaptureResult(_CaptureEvidence):
    acquisition_id: Identifier
    frame_id: Identifier
    observation_sha256: Sha256
    media_sha256: Sha256
    raw_acquisition_sha256: Sha256
    camera_source_sha256: Sha256
    capture_window_id: Identifier
    capture_lower_ns: Annotated[int, Field(ge=0)]
    capture_upper_ns: int

    @model_validator(mode="after")
    def ordered_capture(self) -> Self:
        if self.capture_upper_ns < self.capture_lower_ns:
            raise ValueError("fresh frame capture bracket is reversed")
        return self


class InitialFrameCaptureRecord(_CaptureEvidence):
    schema_version: Literal["visual.workbench.initial-frame-capture.v1"] = (
        "visual.workbench.initial-frame-capture.v1"
    )
    origin: InitialFrameCaptureOrigin
    produced_publication_hash: Sha256
    budget_before_sha256: Sha256
    budget_after_sha256: Sha256
    status: Literal["RESERVED", "TAKEN", "CAPTURED"] = "RESERVED"
    captured: InitialFrameCaptureResult | None = None

    @model_validator(mode="after")
    def coherent_result(self) -> Self:
        result = self.captured
        if (self.status == "CAPTURED") != (result is not None):
            raise ValueError("completed capture requires its actual acquisition")
        if result is not None and (
            result.acquisition_id == self.origin.original_acquisition_id
            or result.frame_id == self.origin.original_frame_id
            or result.observation_sha256 == self.origin.original_observation_sha256
            or result.capture_window_id == self.origin.capture_window_id
            or result.camera_source_sha256 != self.origin.camera_source_sha256
        ):
            raise ValueError("capture result repeats the original frame or changes camera source")
        return self

    def digest(self) -> str:
        return digest(self.model_dump(mode="json"))
