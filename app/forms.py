from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, BooleanField, SubmitField, IntegerField,
    SelectField, DateField, SelectMultipleField, widgets
)
from wtforms.validators import ValidationError, DataRequired, Email, EqualTo, NumberRange
from flask_login import current_user
from app.models import *
import datetime


# ===== AUTH FORMS =====
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')


class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    password2 = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    fullname = StringField('Full Name', validators=[DataRequired()])
    submit = SubmitField('Register')

    def validate_username(self, username):
        user = User.query.filter_by(username=self.username.data).first()
        if user is not None:
            raise ValidationError('Please use a different username.')


# ===== TEAM MANAGEMENT =====
class AddteamForm(FlaskForm):
    id = IntegerField('Team number', validators=[DataRequired()])
    teamName = StringField('Team name', validators=[DataRequired()])
    submit = SubmitField('Add')

    def validate_id(self, id):
        team = Team.query.filter_by(id=id.data).first()
        if team is not None:
            raise ValidationError('Team already exists.')

    def validate_teamName(self, teamName):
        team = Team.query.filter_by(teamName=teamName.data).first()
        if team is not None:
            raise ValidationError('Team name already taken.')


class DeleteteamForm(FlaskForm):
    team_id = SelectField('Select Team to Delete', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Delete Team')

    def __init__(self, *args, **kwargs):
        super(DeleteteamForm, self).__init__(*args, **kwargs)
        self.team_id.choices = [(t.id, t.teamName) for t in Team.query.all()]


# ===== USER MANAGEMENT =====
class AdduserForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    fullname = StringField('Full Name', validators=[DataRequired()])
    submit = SubmitField('Register')

    def validate_username(self, username):
        user = User.query.filter_by(username=self.username.data).first()
        if user is not None:
            raise ValidationError('Please use a different username.')


class UserChoiceIterable(object):
    def __iter__(self):
        users = User.query.join(Team).filter(Team.teamName == "Admin").all()
        seen = set()
        choices = []
        for user in users:
            label = f"{user.fullname} ({user.username})"
            if label not in seen:
                choices.append((user.id, label))
                seen.add(label)
        choices.sort(key=lambda x: x[1].lower())
        for choice in choices:
            yield choice


class DeleteuserForm(FlaskForm):
    ids = SelectField('Choose User', coerce=int, choices=UserChoiceIterable())
    submit = SubmitField('Delete')


# ===== ROOM BOOKING =====
class RoomChoiceIterable(object):
    def __iter__(self):
        rooms = Room.query.all()
        choices = [(room.id, room.roomName) for room in rooms]
        for choice in choices:
            yield choice


class BookmeetingForm(FlaskForm):
    title = StringField('Booking Purpose', validators=[DataRequired()])
    rooms = SelectField('Choose room', coerce=int)
    date = DateField('Choose date', format="%Y-%m-%d", validators=[DataRequired()])
    startTime = SelectField('Choose starting time (24hr)', coerce=int, choices=[(i, i) for i in range(9, 19)])
    duration = SelectField('Duration (hours)', coerce=int, choices=[(i, i) for i in range(1, 6)])
    
    participants_user = SelectMultipleField(
        'Collaborative Group Attendees',
        coerce=int,
        option_widget=widgets.CheckboxInput(),
        widget=widgets.ListWidget(prefix_label=False),
        validators=[DataRequired()]
    )

    submit = SubmitField('Request Smart Reservation')

    def __init__(self, *args, **kwargs):
        super(BookmeetingForm, self).__init__(*args, **kwargs)
        try:
            from app import db
            with db.session.no_autoflush:
                users = User.query.join(Team).filter(Team.teamName == "Admin").distinct().all()
                self.participants_user.choices = [
                    (u.id, f"{u.fullname} ({u.username})") for u in users
                ]
        except Exception:
            self.participants_user.choices = []

    def validate_title(self, title):
        meeting = Meeting.query.filter_by(title=self.title.data).first()
        if meeting is not None:
            raise ValidationError('Please use another meeting title.')

    def validate_date(self, date):
        if self.date.data < datetime.datetime.now().date():
            raise ValidationError('You can only book for day after today.')


class MeetingChoiceIterable(object):
    def __iter__(self):
        meetings = Meeting.query.filter_by(bookerId=current_user.id).all()
        choices = [
            (meeting.id, f'{meeting.title} in {Room.query.filter_by(id=meeting.roomId).first().roomName} '
                         f'start at {meeting.date.date()} from {meeting.startTime}')
            for meeting in meetings
        ]
        for choice in choices:
            yield choice


class CancelbookingForm(FlaskForm):
    ids = SelectField('Choose reservation to cancel', coerce=int, choices=MeetingChoiceIterable())
    submit = SubmitField('Cancel Reservation')


# ===== OTHER ANALYTICAL FORMS =====
class RoomavailableForm(FlaskForm):
    date = DateField('Choose date', format="%Y-%m-%d", validators=[DataRequired()])
    startTime = SelectField('Choose starting time(in 24hr expression)', coerce=int, choices=[(i, i) for i in range(9, 19)])
    duration = SelectField('Duration (hours)', coerce=int, choices=[(i, i) for i in range(1, 6)])
    projector = BooleanField('Need Projector?')
    whiteboard = BooleanField('Need Whiteboard?')
    max_budget = IntegerField('Max Budget per Hour (₹)', validators=[NumberRange(min=0)], default=1000)
    submit = SubmitField('Check Predictive Availability')


class RoomoccupationForm(FlaskForm):
    date = DateField('Choose date', format="%Y-%m-%d", validators=[DataRequired()])
    submit = SubmitField('Check Status')


class MeetingChoiceAllIterable(object):
    def __iter__(self):
        meetings = Meeting.query.all()
        choices = [
            (meeting.id, f'{meeting.title} in {Room.query.filter_by(id=meeting.roomId).first().roomName} '
                         f'start at {meeting.date.date()} from {meeting.startTime}')
            for meeting in meetings
        ]
        for choice in choices:
            yield choice


class MeetingparticipantsForm(FlaskForm):
    ids = SelectField('Choose reservation', coerce=int, choices=MeetingChoiceAllIterable())
    submit = SubmitField('View Participants')


class CostaccruedForm(FlaskForm):
    startdate = DateField('Choose start date', format="%Y-%m-%d", validators=[DataRequired()])
    enddate = DateField('Choose end date', format="%Y-%m-%d", validators=[DataRequired()])
    submit = SubmitField('Check Cost Summary')

    def validate_enddate(self, enddate):
        if enddate.data < self.startdate.data:
            raise ValidationError('End Date must be after Start Date')
