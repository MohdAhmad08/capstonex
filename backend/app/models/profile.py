import uuid
from sqlalchemy import String, Integer, Float, ForeignKey, Text, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base, GUID
from app.models.base import UUIDMixin, TimestampMixin


class StudentProfile(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "student_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    university: Mapped[str | None] = mapped_column(String(180), nullable=True)
    course: Mapped[str | None] = mapped_column(String(120), nullable=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    year: Mapped[str | None] = mapped_column(String(32), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)

    programming_languages: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    frameworks: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    databases: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    ai_ml_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    cloud_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    cybersecurity_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    interests: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preferred_domain: Mapped[str | None] = mapped_column(String(120), nullable=True)
    project_duration_weeks: Mapped[int] = mapped_column(Integer, default=16, nullable=False)
    team_size: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    budget_tier: Mapped[str] = mapped_column(String(64), default="Free / Open Source", nullable=False)
    available_resources: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    difficulty_preference: Mapped[str] = mapped_column(String(32), default="Intermediate", nullable=False)
    research_goals: Mapped[str | None] = mapped_column(Text, nullable=True)
    career_goals: Mapped[str | None] = mapped_column(Text, nullable=True)
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="profile")
    student_skills: Mapped[list["StudentSkill"]] = relationship(
        "StudentSkill", back_populates="profile", cascade="all, delete-orphan"
    )


class Skill(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "skills"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)


class StudentSkill(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "student_skills"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        GUID(), ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    proficiency_level: Mapped[str] = mapped_column(String(32), default="Intermediate", nullable=False)
    years_experience: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    profile: Mapped[StudentProfile] = relationship("StudentProfile", back_populates="student_skills")
    skill: Mapped[Skill] = relationship("Skill")

    __table_args__ = (
        UniqueConstraint("profile_id", "skill_id", name="uq_student_profile_skill"),
    )
