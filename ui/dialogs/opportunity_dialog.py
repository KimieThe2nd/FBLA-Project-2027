"""Create/edit form for an Opportunity. The same form serves both cases -
if `opportunity` is passed in, Save calls update_details() instead of
create()."""

from PySide6.QtWidgets import QDialog, QLabel, QMessageBox, QScrollArea, QTextEdit, QVBoxLayout, QWidget

from models.opportunity import Opportunity
from models.user import User
from services.opportunity_service import OpportunityService
from ui.components import LabeledInput, PillButton


class OpportunityDialog(QDialog):
    def __init__(
        self,
        organization: User,
        opportunity_service: OpportunityService,
        opportunity: Opportunity | None = None,
        parent=None,
    ):
        super().__init__(parent)
        self._organization = organization
        self._service = opportunity_service
        self._opportunity = opportunity
        self.result_opportunity: Opportunity | None = None

        self.setWindowTitle("Edit Opportunity" if opportunity else "New Opportunity")
        self.setMinimumSize(460, 560)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        outer.addWidget(scroll)

        body = QWidget()
        scroll.setWidget(body)
        body.setAutoFillBackground(False)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(12)

        heading = QLabel("Edit Opportunity" if opportunity else "New Opportunity")
        heading.setObjectName("FormHeading")
        layout.addWidget(heading)

        self.title_input = LabeledInput("Title", "Weekend Food Distribution")
        layout.addWidget(self.title_input)

        description_label = QLabel("Description")
        description_label.setObjectName("FieldLabel")
        layout.addWidget(description_label)
        self.description_input = QTextEdit()
        self.description_input.setFixedHeight(70)
        layout.addWidget(self.description_input)

        self.category_input = LabeledInput("Category", "Hunger Relief")
        layout.addWidget(self.category_input)
        self.location_input = LabeledInput("Location", "Riverside Community Center")
        layout.addWidget(self.location_input)
        self.date_input = LabeledInput("Event Date (YYYY-MM-DD)", "2027-03-20")
        layout.addWidget(self.date_input)
        self.start_time_input = LabeledInput("Start Time (HH:MM)", "09:00")
        layout.addWidget(self.start_time_input)
        self.end_time_input = LabeledInput("End Time (HH:MM)", "12:00")
        layout.addWidget(self.end_time_input)
        self.capacity_input = LabeledInput("Volunteers Needed", "5")
        layout.addWidget(self.capacity_input)
        self.min_age_input = LabeledInput("Minimum Age (optional)", "")
        layout.addWidget(self.min_age_input)
        self.skills_input = LabeledInput("Required Skills (comma-separated)", "")
        layout.addWidget(self.skills_input)
        self.deadline_input = LabeledInput("Application Deadline (optional, YYYY-MM-DD)", "")
        layout.addWidget(self.deadline_input)

        instructions_label = QLabel("Special Instructions")
        instructions_label.setObjectName("FieldLabel")
        layout.addWidget(instructions_label)
        self.instructions_input = QTextEdit()
        self.instructions_input.setFixedHeight(50)
        layout.addWidget(self.instructions_input)

        if opportunity is not None:
            self._load(opportunity)

        save_btn = PillButton("Save", variant="primary")
        save_btn.setDefault(True)
        save_btn.clicked.connect(self._handle_save)
        layout.addWidget(save_btn)

        cancel_btn = PillButton("Cancel", variant="link")
        cancel_btn.clicked.connect(self.reject)
        layout.addWidget(cancel_btn)

    def _load(self, opportunity: Opportunity) -> None:
        self.title_input.set_text(opportunity.title)
        self.description_input.setPlainText(opportunity.description)
        self.category_input.set_text(opportunity.category)
        self.location_input.set_text(opportunity.location)
        self.date_input.set_text(opportunity.event_date)
        self.start_time_input.set_text(opportunity.start_time)
        self.end_time_input.set_text(opportunity.end_time)
        self.capacity_input.set_text(str(opportunity.capacity))
        self.min_age_input.set_text(str(opportunity.min_age) if opportunity.min_age is not None else "")
        self.skills_input.set_text(", ".join(opportunity.required_skills))
        self.deadline_input.set_text(opportunity.application_deadline)
        self.instructions_input.setPlainText(opportunity.special_instructions)

    def _handle_save(self) -> None:
        skills = [s.strip() for s in self.skills_input.text().split(",") if s.strip()]
        common_fields = dict(
            title=self.title_input.text(),
            description=self.description_input.toPlainText(),
            category=self.category_input.text(),
            location=self.location_input.text(),
            event_date=self.date_input.text(),
            start_time=self.start_time_input.text(),
            end_time=self.end_time_input.text(),
            capacity=self.capacity_input.text(),
            required_skills=skills,
            min_age=self.min_age_input.text(),
            special_instructions=self.instructions_input.toPlainText(),
            application_deadline=self.deadline_input.text(),
        )

        if self._opportunity is not None:
            ok, message = self._service.update_details(self._organization, self._opportunity, **common_fields)
            opportunity = self._opportunity if ok else None
        else:
            ok, message, opportunity = self._service.create(self._organization, **common_fields)

        if not ok:
            QMessageBox.warning(self, "Could Not Save Opportunity", message)
            return

        self.result_opportunity = opportunity
        self.accept()
