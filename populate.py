# populate.py (Updated & Safe Version)

from app import app, db
from datetime import datetime
from app.models import *
from werkzeug.security import generate_password_hash

# --- Poora code app context ke andar chalega ---
with app.app_context():

    try:
        # 1. Purani tables delete karke naya structure banao
        db.drop_all()
        db.create_all()
        print("✅ Database tables created/recreated successfully.")

        # 2. Add Team data
        team_data = [
            Team(id=1, teamName='Admin'), Team(id=2, teamName='Manage'),
            Team(id=3, teamName='Ops'), Team(id=4, teamName='Dev'),
            Team(id=5, teamName='HR'), Team(id=6, teamName='Market')
        ]
        db.session.add_all(team_data)

        # 3. Add Admin & Users
        admin_user = User(id=1, username='admin', fullname='admin', position='admin', teamId=1)
        admin_user.set_password('admin')

        users_data = [
            admin_user,
            User(id=2, username='apple', fullname='Apple', position='CEO', teamId=2,
                 password_hash=generate_password_hash('apple')),
            User(id=3, username='bob', fullname='Bob', position='CTO', teamId=4,
                 password_hash=generate_password_hash('bob')),
            User(id=4, username='cat', fullname='Cat', position='employee', teamId=3,
                 password_hash=generate_password_hash('cat')),
            User(id=5, username='dave', fullname='Dave', position='pm', teamId=4,
                 password_hash=generate_password_hash('dave')),
            User(id=6, username='eve', fullname='Eve', position='employee', teamId=6,
                 password_hash=generate_password_hash('eve')),
            User(id=7, username='frank', fullname='Frank', position='employee', teamId=5,
                 password_hash=generate_password_hash('frank')),
            User(id=8, username='george', fullname='George', position='manager', teamId=3,
                 password_hash=generate_password_hash('george'))
        ]
        db.session.add_all(users_data)

        # 4. Add Rooms
        rooms_data = [
            Room(id=1, roomName='room1', telephone=True, projector=True, whiteboard=True, cost=500),
            Room(id=2, roomName='room2', telephone=False, projector=True, whiteboard=True, cost=300),
            Room(id=3, roomName='room3', telephone=False, projector=False, whiteboard=True, cost=100),
            Room(id=4, roomName='room4', telephone=False, projector=False, whiteboard=True, cost=100)
        ]
        db.session.add_all(rooms_data)

        # 5. Add Business Partners
        partner_data = [
            Businesspartner(id=1, name='Zeus', representing='Thunder electricity', position='CEO'),
            Businesspartner(id=2, name='Yan', representing='Facebook', position='CTO'),
            Businesspartner(id=3, name='Xanos', representing='Avengers', position='Boss')
        ]
        db.session.add_all(partner_data)

        # 6. Add Meetings
        meeting9 = Meeting(id=9, title='past meeting', teamId=3, roomId=2, bookerId=2,
                           date=datetime(2024, 2, 15), startTime=10, endTime=14, duration=4)
        meeting15 = Meeting(id=15, title='future meeting1', teamId=3, roomId=2, bookerId=2,
                            date=datetime(2026, 3, 15), startTime=11, endTime=14, duration=3)
        meeting16 = Meeting(id=16, title='future meeting2', teamId=6, roomId=3, bookerId=6,
                            date=datetime(2026, 3, 15), startTime=10, endTime=13, duration=3)
        meeting17 = Meeting(id=17, title='future meeting3', teamId=6, roomId=3, bookerId=6,
                            date=datetime(2026, 3, 15), startTime=15, endTime=19, duration=4)
        db.session.add_all([meeting9, meeting15, meeting16, meeting17])

        # 7. Add Logs and Participants
        costlog_data = [
            CostLog(id=10, teamId=4, teamName='Dev', title='past meeting', date=datetime(2024, 2, 15),
                    cost=1200),
            CostLog(id=15, teamId=3, teamName='Ops', title='future meeting1', date=datetime(2026, 3, 15),
                    cost=900),
            CostLog(id=16, teamId=6, teamName='Market', title='future meeting2', date=datetime(2026, 3, 15),
                    cost=300),
            CostLog(id=17, teamId=6, teamName='Market', title='future meeting3', date=datetime(2026, 3, 15),
                    cost=400)
        ]
        participants_data = [
            Participants_user(id=1, meeting='future meeting1', userId=2),
            Participants_user(id=2, meeting='future meeting1', userId=4),
            Participants_partner(id=1, meeting='future meeting1', partnerId=2),
            Participants_user(id=3, meeting='future meeting2', userId=2),
            Participants_user(id=4, meeting='future meeting2', userId=4),
            Participants_partner(id=2, meeting='future meeting2', partnerId=2),
            Participants_user(id=5, meeting='future meeting3', userId=7),
            Participants_user(id=6, meeting='future meeting3', userId=4),
            Participants_partner(id=3, meeting='future meeting3', partnerId=1),
            Participants_user(id=7, meeting='past meeting', userId=2),
            Participants_user(id=8, meeting='past meeting', userId=7),
            Participants_partner(id=4, meeting='past meeting', partnerId=3)
        ]
        db.session.add_all(costlog_data)
        db.session.add_all(participants_data)

        # Commit all changes
        db.session.commit()
        print("✅ Database fully created and populated successfully!")

    except Exception as e:
        db.session.rollback()
        print("❌ Error during database population:", e)
