"""Builds the services once and holds them for the application."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

from khetsetu_shared.database import DatabaseManager

from app.core.clock import today_in_india
from app.core.config import CoreSettings
from app.core.hasher import PasswordHasher
from app.notifications.channels import ConsoleChannel
from app.notifications.scheme_notices import SchemeNoticeWriter
from app.notifications.templates import NotificationTemplates
from app.repositories.unit_of_work import DatabaseUnitOfWork, UnitOfWork
from app.services.auth_service import AuthService
from app.services.cycle_service import CycleService
from app.services.daily_jobs import DailyJobs
from app.services.expense_service import ExpenseService
from app.services.farm_context_service import FarmContextService
from app.services.farm_record_loader import FarmRecordLoader
from app.services.farmer_access import FarmerAccessGuard, FarmerAccessPolicy
from app.services.farmer_service import FarmerService
from app.services.field_service import FieldService
from app.services.income_service import IncomeService
from app.services.lockout_policy import LockoutPolicy
from app.services.master_data_service import CropService, SeasonService
from app.services.notification_service import NotificationService
from app.services.question_service import QuestionService
from app.services.report_service import ReportService
from app.services.scheme_matching_service import SchemeMatchingService
from app.services.scheme_service import SchemeService
from app.services.season_reminder_service import ReminderSchedule, SeasonReminderService
from app.services.setting_service import SettingService
from app.services.user_service import UserService


@dataclass(frozen=True)
class ServiceContainer:
    """The services the API routes use."""

    auth: AuthService
    users: UserService
    farmers: FarmerService
    fields: FieldService
    cycles: CycleService
    expenses: ExpenseService
    crops: CropService
    seasons: SeasonService
    incomes: IncomeService
    reports: ReportService
    settings: SettingService
    notifications: NotificationService
    schemes: SchemeService
    matching: SchemeMatchingService
    farm_context: FarmContextService
    questions: QuestionService
    daily: DailyJobs


def build_container(settings: CoreSettings, database: DatabaseManager) -> ServiceContainer:
    """Wire the real services from settings and a database manager."""
    hasher = PasswordHasher()
    max_page_size = settings.max_page_size
    access_policy = FarmerAccessPolicy()
    guard = FarmerAccessGuard(access_policy)
    loader = FarmRecordLoader(guard)

    def unit_of_work_factory() -> DatabaseUnitOfWork:
        return DatabaseUnitOfWork(database)

    policy = LockoutPolicy(settings.max_failed_logins, timedelta(minutes=settings.lockout_minutes))
    notifications = NotificationService(unit_of_work_factory, [ConsoleChannel()], max_page_size)
    templates = NotificationTemplates()
    matching = SchemeMatchingService(
        unit_of_work_factory,
        notifications,
        SchemeNoticeWriter(templates),
        guard,
        today_in_india,
        max_page_size,
    )
    return ServiceContainer(
        auth=AuthService(unit_of_work_factory, hasher, policy),
        users=UserService(unit_of_work_factory, hasher, max_page_size),
        farmers=FarmerService(
            unit_of_work_factory, hasher, access_policy, max_page_size, matching.match_farmer
        ),
        fields=FieldService(unit_of_work_factory, guard, loader, max_page_size),
        cycles=CycleService(unit_of_work_factory, loader, max_page_size),
        expenses=ExpenseService(unit_of_work_factory, guard, loader, max_page_size),
        crops=CropService(unit_of_work_factory, max_page_size),
        seasons=SeasonService(unit_of_work_factory, max_page_size),
        incomes=IncomeService(unit_of_work_factory, guard, loader, max_page_size),
        reports=ReportService(unit_of_work_factory, guard),
        settings=SettingService(unit_of_work_factory),
        notifications=notifications,
        schemes=SchemeService(unit_of_work_factory, matching.match_scheme, max_page_size),
        matching=matching,
        farm_context=FarmContextService(unit_of_work_factory, guard),
        questions=QuestionService(unit_of_work_factory, notifications, templates, today_in_india),
        daily=DailyJobs(
            _build_reminders(settings, unit_of_work_factory, notifications, templates), matching
        ),
    )


def _build_reminders(
    settings: CoreSettings,
    unit_of_work_factory: Callable[[], UnitOfWork],
    notifications: NotificationService,
    templates: NotificationTemplates,
) -> SeasonReminderService:
    schedule = ReminderSchedule(settings.reminder_days_before, settings.second_reminder_days_before)
    return SeasonReminderService(
        unit_of_work_factory, notifications, templates, today_in_india, schedule
    )
