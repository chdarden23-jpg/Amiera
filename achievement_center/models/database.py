from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Integer, Float, Boolean, DateTime, ForeignKey, ForeignKeyConstraint, JSON, UniqueConstraint
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()

def utcnow():
    return datetime.now(timezone.utc)

class Goal(Base):
    __tablename__ = "ac_goals"
    id = Column(String(64), primary_key=True, unique=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    title = Column(Text, nullable=False)
    objective_text = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="draft")  # draft, active, paused, archived, completed, deleted
    active_version_id = Column(String(64), nullable=True)
    timezone = Column(String(64), nullable=False, default="America/New_York")
    target_date = Column(String(10), nullable=True)
    success_criteria = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

class IntakeDraft(Base):
    __tablename__ = "ac_intake_drafts"
    id = Column(String(64), primary_key=True, unique=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    goal_id = Column(String(64), nullable=True)
    status = Column(String(32), nullable=False, default="in_progress")  # in_progress, ready, generated, archived
    current_step_index = Column(Integer, default=0)
    timezone = Column(String(64), nullable=False, default="America/New_York")
    current_question_json = Column(JSON, nullable=True)
    extracted_facts_json = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )

class IntakeQA(Base):
    __tablename__ = "ac_intake_qas"
    id = Column(String(64), primary_key=True, unique=True)
    draft_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    sequence_num = Column(Integer, nullable=False)
    category_key = Column(String(64), nullable=False)
    question_text = Column(Text, nullable=False)
    answer_text = Column(Text, nullable=True)
    skipped = Column(Boolean, default=False)
    is_required = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["draft_id", "member_id"], ["ac_intake_drafts.id", "ac_intake_drafts.member_id"]),
UniqueConstraint("member_id", "draft_id", "category_key", name="uq_ac_draft_category"),)

class StrategyProposal(Base):
    __tablename__ = "ac_strategy_proposals"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    version_number = Column(Integer, nullable=False, default=1)
    status = Column(String(32), nullable=False, default="proposed")  # proposed, approved, superseded
    payload_json = Column(JSON, nullable=False)
    review_report_json = Column(JSON, default=dict)
    draft_id = Column(String(64), nullable=True)
    idempotency_key = Column(String(128), nullable=True)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
        ForeignKeyConstraint(["draft_id", "member_id"], ["ac_intake_drafts.id", "ac_intake_drafts.member_id"]),
UniqueConstraint("member_id", "idempotency_key", name="uq_ac_member_idempotency"),)
    created_at = Column(DateTime(timezone=True), default=utcnow)

class ApprovedPlanVersion(Base):
    __tablename__ = "ac_approved_plan_versions"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    proposal_id = Column(String(64), nullable=False)
    version_number = Column(Integer, nullable=False)
    approved_start_date = Column(String(10), nullable=False)
    snapshot_json = Column(JSON, nullable=False)
    approved_at = Column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
        ForeignKeyConstraint(["proposal_id", "member_id"], ["ac_strategy_proposals.id", "ac_strategy_proposals.member_id"]),
UniqueConstraint("member_id", "proposal_id", name="uq_ac_approved_proposal"),)

class Milestone(Base):
    __tablename__ = "ac_milestones"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    plan_version_id = Column(String(64), nullable=True)
    title = Column(Text, nullable=False)
    description = Column(Text, default="")
    due_date = Column(String(10), nullable=True)
    prerequisites_json = Column(JSON, default=list)
    completion_criteria = Column(Text, nullable=False)
    status = Column(String(32), default="pending")  # pending, in_progress, completed
    order_index = Column(Integer, default=0)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )

class GoalAction(Base):
    __tablename__ = "ac_actions"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    milestone_id = Column(String(64), nullable=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    plan_version_id = Column(String(64), nullable=True)
    title = Column(Text, nullable=False)
    deliverable = Column(Text, default="")
    scheduled_date = Column(String(10), nullable=True)
    dependency_ids_json = Column(JSON, default=list)
    estimated_minutes = Column(Integer, nullable=True)  # planning metadata only, never mandatory
    status = Column(String(32), default="pending")  # pending, completed, cancelled
    origin_key = Column(String(128), nullable=True, unique=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
        ForeignKeyConstraint(["milestone_id", "member_id"], ["ac_milestones.id", "ac_milestones.member_id"]),
    )

class Routine(Base):
    __tablename__ = "ac_goal_routines"
    id = Column(String(64), primary_key=True, unique=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    goal_id = Column(String(64), nullable=True)
    plan_version_id = Column(String(64), nullable=True)
    name = Column(Text, nullable=False)
    recurrence_rule = Column(String(128), nullable=False, default="DAILY")  # DAILY, WEEKDAYS, MON,WED,FRI, etc.
    start_date = Column(String(10), nullable=True)
    is_standalone = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    origin_key = Column(String(128), nullable=True, unique=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )

class RoutineStep(Base):
    __tablename__ = "ac_goal_routine_steps"
    id = Column(String(64), primary_key=True, unique=True)
    routine_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    order_index = Column(Integer, nullable=False, default=0)
    title = Column(Text, nullable=False)
    is_active = Column(Boolean, default=True)
    __table_args__ = (
        ForeignKeyConstraint(["routine_id", "member_id"], ["ac_goal_routines.id", "ac_goal_routines.member_id"]),
    )

class CalendarEvent(Base):
    __tablename__ = "ac_goal_calendar_events"
    id = Column(String(64), primary_key=True, unique=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    goal_id = Column(String(64), nullable=True)
    milestone_id = Column(String(64), nullable=True)
    action_id = Column(String(64), nullable=True)
    routine_id = Column(String(64), nullable=True)
    event_type = Column(String(32), nullable=False)  # milestone, dated_action, routine_instance, reminder
    title = Column(Text, nullable=False)
    event_date = Column(String(10), nullable=False, index=True)
    timezone = Column(String(64), default="America/New_York")
    status = Column(String(32), default="scheduled")
    origin_key = Column(String(128), nullable=True, unique=True)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )

class CompletionEvent(Base):
    __tablename__ = "ac_goal_completion_events"
    id = Column(String(64), primary_key=True, unique=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    goal_id = Column(String(64), nullable=True, index=True)
    item_type = Column(String(32), nullable=False)  # routine_step, dated_action, milestone
    item_id = Column(String(64), nullable=False, index=True)
    routine_id = Column(String(64), nullable=True)
    local_date = Column(String(10), nullable=False, index=True)
    completed = Column(Boolean, default=True)
    completed_at = Column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        UniqueConstraint("member_id", "item_type", "item_id", "local_date", name="uq_ac_member_item_date"),
    )

class Measurement(Base):
    __tablename__ = "ac_measurements"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    metric_name = Column(Text, nullable=False)
    baseline_value = Column(Float, nullable=True)  # NULL = unknown
    current_value = Column(Float, nullable=True)
    target_value = Column(Float, nullable=True)
    unit = Column(String(64), default="")
    observation_method = Column(Text, default="")
    recorded_at = Column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )

class ResearchRecord(Base):
    __tablename__ = "ac_research_records"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    milestone_id = Column(String(64), nullable=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    query_text = Column(Text, nullable=False)
    synthesis = Column(Text, nullable=False)
    implications = Column(Text, default="")
    limitations = Column(Text, default="")
    is_fixture = Column(Boolean, default=False)
    provider_name = Column(String(64), default="fixture")
    sources_json = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )

class GoalNote(Base):
    __tablename__ = "ac_goal_notes"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    note_type = Column(String(32), default="observation")
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )

class RevisionHistory(Base):
    __tablename__ = "ac_revision_history"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    revision_type = Column(String(64), nullable=False)
    summary = Column(Text, nullable=False)
    diff_json = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )

class DocumentExport(Base):
    __tablename__ = "ac_document_exports"
    id = Column(String(64), primary_key=True, unique=True)
    goal_id = Column(String(64), nullable=False, index=True)
    member_id = Column(String(64), primary_key=True, nullable=False, index=True)
    export_type = Column(String(64), nullable=False)
    filename = Column(String(240), nullable=False)
    sha256 = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        ForeignKeyConstraint(["goal_id", "member_id"], ["ac_goals.id", "ac_goals.member_id"]),
    )
