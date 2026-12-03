"""Profile editing. Shows volunteer fields or organization fields depending
on the signed-in account's stored role. List-valued fields (interests,
skills, etc.) are edited as comma-separated text for now - a tag-style
picker UI is a Phase 8 polish item, not core functionality."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QScrollArea, QTextEdit, QVBoxLayout, QWidget

from core.enums import AccountType
from models.user import User
from services.profile_service import ProfileService
from ui.components import Card, LabeledInput, PillButton, show_toast


def _split_list(text: str) -> list[str]:
    return [item.strip() for item in text.split(",") if item.strip()]


def _join_list(items: list[str]) -> str:
    return ", ".join(items)


class ProfilePage(QWidget):
    saved = Signal(object)  # User
    go_back = Signal()

    def __init__(self, profile_service: ProfileService | None = None, parent=None):
        super().__init__(parent)
        self._profile_service = profile_service or ProfileService()
        self._user: User | None = None
        self.setObjectName("AuthPage")
        self.setAttribute(Qt.WA_StyledBackground, True)

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignHCenter)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.viewport().setAutoFillBackground(False)
        scroll.setFixedWidth(520)
        outer.addWidget(scroll)

        card = Card()
        scroll.setWidget(card)
        card.setAutoFillBackground(False)
        self._form = QVBoxLayout(card)
        self._form.setContentsMargins(40, 40, 40, 40)
        self._form.setSpacing(14)

        heading = QLabel("Edit Profile")
        heading.setObjectName("FormHeading")
        heading.setAlignment(Qt.AlignCenter)
        self._form.addWidget(heading)

        self._build_volunteer_fields()
        self._build_organization_fields()

        save_btn = PillButton("Save Changes", variant="primary")
        save_btn.clicked.connect(self._handle_save)
        self._form.addWidget(save_btn)

        back_btn = PillButton("Back", variant="link")
        back_btn.clicked.connect(self.go_back.emit)
        self._form.addWidget(back_btn)

    def _build_volunteer_fields(self) -> None:
        self.v_location = LabeledInput("Location", "City, State")
        self.v_age = LabeledInput("Age (optional)", "Used to check minimum-age requirements")
        self.v_interests = LabeledInput("Interests", "e.g. Education, Environment")
        self.v_skills = LabeledInput("Skills", "e.g. Tutoring, First Aid")
        self.v_availability = LabeledInput("Availability", "e.g. Saturdays, Weekday evenings")
        self.v_categories = LabeledInput("Preferred Categories", "e.g. Education, Animal Welfare")

        goals_label = QLabel("Volunteering Goals")
        goals_label.setObjectName("FieldLabel")
        self.v_goals = QTextEdit()
        self.v_goals.setPlaceholderText("What do you hope to accomplish through volunteering?")
        self.v_goals.setFixedHeight(80)

        self._volunteer_widgets = [
            self.v_location,
            self.v_age,
            self.v_interests,
            self.v_skills,
            self.v_availability,
            self.v_categories,
            goals_label,
            self.v_goals,
        ]
        for widget in self._volunteer_widgets:
            self._form.addWidget(widget)

    def _build_organization_fields(self) -> None:
        self.o_name = LabeledInput("Organization Name", "")
        self.o_contact = LabeledInput("Contact Person's Name", "")
        self.o_location = LabeledInput("Location", "City, State")
        self.o_categories = LabeledInput("Cause Categories", "e.g. Hunger Relief, Environment")
        self.o_phone = LabeledInput("Contact Phone", "")

        desc_label = QLabel("Description")
        desc_label.setObjectName("FieldLabel")
        self.o_description = QTextEdit()
        self.o_description.setFixedHeight(70)

        mission_label = QLabel("Mission")
        mission_label.setObjectName("FieldLabel")
        self.o_mission = QTextEdit()
        self.o_mission.setFixedHeight(70)

        self._organization_widgets = [
            self.o_name,
            self.o_contact,
            self.o_location,
            self.o_categories,
            self.o_phone,
            desc_label,
            self.o_description,
            mission_label,
            self.o_mission,
        ]
        for widget in self._organization_widgets:
            self._form.addWidget(widget)

    def load_user(self, user: User) -> None:
        self._user = user
        is_volunteer = user.account_type == AccountType.VOLUNTEER

        for widget in self._volunteer_widgets:
            widget.setVisible(is_volunteer)
        for widget in self._organization_widgets:
            widget.setVisible(not is_volunteer)

        if is_volunteer and user.volunteer_profile:
            profile = user.volunteer_profile
            self.v_location.set_text(profile.location)
            self.v_age.set_text(str(profile.age) if profile.age is not None else "")
            self.v_interests.set_text(_join_list(profile.interests))
            self.v_skills.set_text(_join_list(profile.skills))
            self.v_availability.set_text(_join_list(profile.availability))
            self.v_categories.set_text(_join_list(profile.preferred_categories))
            self.v_goals.setPlainText(profile.goals)
        elif not is_volunteer and user.organization_profile:
            profile = user.organization_profile
            self.o_name.set_text(profile.organization_name)
            self.o_contact.set_text(profile.contact_name)
            self.o_location.set_text(profile.location)
            self.o_categories.set_text(_join_list(profile.cause_categories))
            self.o_phone.set_text(profile.contact_phone)
            self.o_description.setPlainText(profile.description)
            self.o_mission.setPlainText(profile.mission)

    def _handle_save(self) -> None:
        if self._user is None:
            return

        if self._user.account_type == AccountType.VOLUNTEER:
            age_text = self.v_age.text().strip()
            if age_text:
                try:
                    age_value = int(age_text)
                except ValueError:
                    QMessageBox.warning(self, "Invalid Age", "Age must be a whole number.")
                    return
                if age_value < 0:
                    QMessageBox.warning(self, "Invalid Age", "Age cannot be negative.")
                    return
            else:
                age_value = None

            self._profile_service.update_volunteer_profile(
                self._user,
                location=self.v_location.text().strip(),
                age=age_value,
                interests=_split_list(self.v_interests.text()),
                skills=_split_list(self.v_skills.text()),
                availability=_split_list(self.v_availability.text()),
                preferred_categories=_split_list(self.v_categories.text()),
                goals=self.v_goals.toPlainText().strip(),
            )
        else:
            self._profile_service.update_organization_profile(
                self._user,
                organization_name=self.o_name.text().strip(),
                contact_name=self.o_contact.text().strip(),
                location=self.o_location.text().strip(),
                cause_categories=_split_list(self.o_categories.text()),
                contact_phone=self.o_phone.text().strip(),
                description=self.o_description.toPlainText().strip(),
                mission=self.o_mission.toPlainText().strip(),
            )

        show_toast(self.window(), "Profile saved.")
        self.saved.emit(self._user)
