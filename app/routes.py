from flask import render_template, flash, redirect, request, url_for
from werkzeug.urls import url_parse
from . import app, db
from .forms import *
from flask_login import current_user, login_user, logout_user, login_required
from .models import *
from datetime import datetime, timedelta, date


@app.route('/')
@app.route('/index')
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid username or password')
            return redirect(url_for('login'))
        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get('next')
        if not next_page or url_parse(next_page).netloc != '':
            next_page = url_for('index')
        return redirect(next_page)
    return render_template('login.html', title='Sign In', form=form)


@app.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(username=form.username.data,
                    fullname=form.fullname.data,
                    position='N/A',
                    teamId=1)
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
            flash('Registration successful! You can now sign in.')
            return redirect(url_for('login'))
        except Exception:
            db.session.rollback()
            flash('Registration failed due to a database error.')
            return redirect(url_for('register'))
    return render_template('register.html', title='Register', form=form)


@app.route('/adduser', methods=['GET', 'POST'])
@login_required
def adduser():
    if current_user.username != 'admin':
        flash('Only admin can add users.')
        return redirect(url_for('index'))
    form = AdduserForm()
    if form.validate_on_submit():
        user = User(username=form.username.data,
                    fullname=form.fullname.data,
                    position='N/A',
                    teamId=1)
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
            flash(f'Added user {form.username.data} successfully!')
        except Exception:
            db.session.rollback()
            flash('Failed to add user due to a database error.')
        return redirect(url_for('adduser'))
    return render_template('adduser.html', title='Add User', form=form)


@app.route('/addteam', methods=['GET', 'POST'])
@login_required
def addteam():
    if current_user.username != 'admin':
        flash('Only admin can add teams.')
        return redirect(url_for('index'))
    form = AddteamForm()
    if form.validate_on_submit():
        team = Team(id=form.id.data, teamName=form.teamName.data)
        db.session.add(team)
        db.session.commit()
        flash(f'Team {form.teamName.data} successfully added!')
        return redirect(url_for('addteam'))
    return render_template('addteam.html', title='Add Team', form=form)


@app.route('/deleteteam', methods=['GET', 'POST'])
@login_required
def deleteteam():
    if current_user.username != 'admin':
        flash('Only admin can delete teams.')
        return redirect(url_for('index'))
    form = DeleteteamForm()
    if form.validate_on_submit():
        team = Team.query.filter_by(id=form.ids.data).first()
        meetings = Meeting.query.filter_by(teamId=team.id).all()
        hasFutureBooking = any(m.date > datetime.now() for m in meetings)
        if hasFutureBooking:
            flash('Cannot delete a team that holds future bookings!')
            return redirect(url_for('deleteteam'))
        for user in User.query.filter_by(teamId=team.id).all():
            db.session.delete(user)
        db.session.delete(team)
        db.session.commit()
        flash(f'Team {team.teamName} and its members deleted successfully!')
        return redirect(url_for('index'))
    return render_template('deleteteam.html', title='Delete Team', form=form)


@app.route('/deleteuser', methods=['GET', 'POST'])
@login_required
def deleteuser():
    if current_user.username != 'admin':
        flash('Only admin can delete users.')
        return redirect(url_for('index'))
    form = DeleteuserForm()
    if form.validate_on_submit():
        user = User.query.filter_by(id=form.ids.data).first()
        meetings = Meeting.query.filter_by(bookerId=user.id).all()
        if any(m.date > datetime.now() for m in meetings):
            flash('Cannot delete a user that holds future bookings!')
            return redirect(url_for('deleteuser'))
        db.session.delete(user)
        db.session.commit()
        flash(f'User {user.username} successfully deleted!')
        return redirect(url_for('index'))
    return render_template('deleteuser.html', title='Delete User', form=form)


@app.route('/book', methods=['GET', 'POST'])
@login_required
def book():
    form = BookmeetingForm()
    form.rooms.choices = [(r.id, r.roomName) for r in Room.query.all()]

    if form.validate_on_submit():
        meetingcollisions = Meeting.query.filter_by(
            date=datetime.combine(form.date.data, datetime.min.time())
        ).filter_by(roomId=form.rooms.data).all()

        for meetingcollision in meetingcollisions:
            if (form.startTime.data < meetingcollision.endTime and
               (form.startTime.data + form.duration.data) > meetingcollision.startTime):
                flash(f'Time conflict with booking by '
                      f'{User.query.get(meetingcollision.bookerId).fullname}.')
                return redirect(url_for('book'))

        team = Team.query.get(current_user.teamId)
        room = Room.query.get(form.rooms.data)
        cost = room.cost
        endTime = form.startTime.data + form.duration.data

        meeting = Meeting(
            title=form.title.data,
            teamId=team.id,
            roomId=room.id,
            bookerId=current_user.id,
            date=form.date.data,
            startTime=form.startTime.data,
            endTime=endTime,
            duration=form.duration.data
        )
        db.session.add(meeting)
        db.session.add(CostLog(
            title=form.title.data,
            teamId=team.id,
            teamName=team.teamName,
            date=form.date.data,
            cost=cost * form.duration.data
        ))
        db.session.commit()
        flash('Booking successful!')
        return redirect(url_for('index'))

    return render_template('book.html', title='Book Meeting', form=form)


@app.route('/cancelbooking', methods=['GET', 'POST'])
@login_required
def cancelbooking():
    form = CancelbookingForm()
    if form.validate_on_submit():
        meeting = Meeting.query.get(form.ids.data)
        if meeting.date <= datetime.now():
            flash('Past bookings cannot be canceled.')
            return redirect(url_for('cancelbooking'))
        db.session.delete(meeting)
        db.session.commit()
        flash('Reservation successfully deleted!')
        return redirect(url_for('index'))
    return render_template('cancelbooking.html', title='Cancel Booking', form=form)
@app.route('/roomavailable', methods=['GET', 'POST'])
def roomavailable():
    form = RoomavailableForm()

    # 💰 Fixed rate per room per hour
    ROOM_RATES = {
        "Room 1": 300,
        "Room 2": 500,
        "Room 3": 1000,
        "Room 4": 1500,
        
    }

    if form.validate_on_submit():
        date_selected = form.date.data
        start_time = form.startTime.data
        duration = form.duration.data
        end_time = start_time + duration
        projector_required = form.projector.data
        whiteboard_required = form.whiteboard.data
        max_budget = form.max_budget.data or 999999  # Default if empty

        # 🎯 Fetch all meetings for that date
        meetings = Meeting.query.filter_by(
            date=datetime.combine(date_selected, datetime.min.time())
        ).all()

        # Collect occupied room IDs
        occupied = set()
        for m in meetings:
            # If meeting times overlap with requested slot
            if start_time < m.endTime and end_time > m.startTime:
                occupied.add(m.roomId)

        available_rooms = []
        for room in Room.query.all():
            # Skip if already booked
            if room.id in occupied:
                continue

            # Get hourly rate
            rate = ROOM_RATES.get(room.roomName, 500)
            total_cost = rate * duration

            # Filter by equipment requirements
            if projector_required and not getattr(room, 'projector', False):
                continue
            if whiteboard_required and not getattr(room, 'whiteboard', False):
                continue

            # Filter by budget
            if total_cost > max_budget:
                continue

            available_rooms.append({
                'room': room.roomName,
                'projector': 'Yes' if getattr(room, 'projector', False) else 'No',
                'whiteboard': 'Yes' if getattr(room, 'whiteboard', False) else 'No',
                'rate': rate,
                'duration': duration,
                'total_cost': total_cost
            })

        # ✅ Smart budget-based sorting
        smart_suggestions = sorted(
            available_rooms,
            key=lambda r: abs(r['total_cost'] - max_budget)
        )

        # ❌ No rooms available? Predict next possible slot
        if not smart_suggestions:
            suggestion_time = start_time
            for _ in range(6):  # Try next 6 hours
                suggestion_time += 1
                conflict = any(
                    (suggestion_time < m.endTime and suggestion_time + duration > m.startTime)
                    for m in meetings
                )
                if not conflict:
                    flash(f"No rooms available now. Next possible slot: {suggestion_time}:00 hrs.", "warning")
                    return render_template(
                        'roomavailablelist.html',
                        title='Predictive Suggestion',
                        rooms=[],
                        suggestion=f"{suggestion_time}:00 hrs",
                        total_cost=None
                    )

            # If still no suggestion found
            flash("No rooms available for the next few hours.", "danger")
            return render_template(
                'roomavailablelist.html',
                title='No Availability',
                rooms=[],
                suggestion=None,
                total_cost=None
            )

        # ✅ If matches found
        flash(f"Found {len(smart_suggestions)} matching room(s).", "success")
        return render_template(
            'roomavailablelist.html',
            title='Smart Room Matching Results',
            rooms=smart_suggestions,
            suggestion=None,
            total_cost=None
        )

    # 🧾 On GET request, just show the form
    return render_template(
        'roomavailable.html',
        title='Predictive Availability & Smart Matching',
        form=form,
        current_date=date.today()
    )


from datetime import date

@app.route('/meetingbooker')
def meetingbooker():
    meetings = Meeting.query.order_by(Meeting.date).all()
    current_date = date.today()
    meetingreturns = []

    for m in meetings:
        # Skip unwanted titles
        if m.title.lower().startswith("future meeting"):
            continue
        if m.title.lower().startswith("past meeting"):
            continue

        meetingreturns.append({
            'title': m.title,
            'team': Team.query.get(m.teamId).teamName if m.teamId else "N/A",
            'room': Room.query.get(m.roomId).roomName if m.roomId else "N/A",
            'booker': User.query.get(m.bookerId).fullname if m.bookerId else "N/A",
            'date': m.date.date(),
            'time': f'{m.startTime} to {m.endTime}'
        })

    return render_template(
        'meetingbooker.html',
        meetings=meetingreturns,
        current_date=current_date   # ✅ Added this back
    )



@app.route('/meetingparticipants', methods=['GET', 'POST'])
def meetingparticipants():
    form = MeetingparticipantsForm()
    if form.validate_on_submit():
        meeting = Meeting.query.get(form.ids.data)
        participants = []
        for p in Participants_user.query.filter_by(meeting=meeting.title).all():
            user = User.query.get(p.userId)
            team = Team.query.get(user.teamId)
            participants.append(f'{user.fullname} from {team.teamName}')
        for p in Participants_partner.query.filter_by(meeting=meeting.title).all():
            partner = Businesspartner.query.get(p.partnerId)
            participants.append(f'Partner {partner.name} ({partner.representing})')
        return render_template('meetingparticipants.html',
                               title='Meeting Participants',
                               meetingtitle=meeting.title,
                               participants=participants)
    return render_template('meetingparticipantscheck.html',
                           title='Check Meeting Participants', form=form)


@app.route('/costs', methods=['GET', 'POST'])
def costs():
    form = CostaccruedForm()
    if form.validate_on_submit():
        costlogs = CostLog.query.filter(
            CostLog.date >= datetime.combine(form.startdate.data, datetime.min.time()),
            CostLog.date <= datetime.combine(form.enddate.data, datetime.min.time())
        ).all()
        teams = list(set([c.teamName for c in costlogs]))
        teamcosts = []
        for t in teams:
            total = sum(c.cost for c in costlogs if c.teamName == t)
            teamcosts.append({'teamName': t, 'total': total})
        return render_template('costs.html', title='Cost Summary',
                               startdate=form.startdate.data,
                               enddate=form.enddate.data, teamcosts=teamcosts)
    return render_template('costcheck.html', title='Cost Analysis', form=form)
