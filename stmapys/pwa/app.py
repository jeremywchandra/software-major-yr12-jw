from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin
from flask_bcrypt import Bcrypt
from flask_login import current_user
from datetime import time, datetime

app = Flask(__name__) #part of the magic werkzeug login magic
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db' #makes a database file called users.db
#literally the entire login and user management system (all praise flaskAlchemy)
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)#the line responsible for scrambling the passwords in the database (very secure)
login_manager = LoginManager(app)
login_manager.login_view = 'login'#tells unauthorized users to login

class User(db.Model, UserMixin):#the database model for users.db, consists of user, password and each line
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), nullable=False, unique=True)
    password = db.Column(db.String(150), nullable=False)
    line1 = db.Column(db.String(150), default="")
    line2 = db.Column(db.String(150), default="")
    line3 = db.Column(db.String(150), default="")
    line4 = db.Column(db.String(150), default="")
    line5 = db.Column(db.String(150), default="")
    line6 = db.Column(db.String(150), default="")
    line7 = db.Column(db.String(150), default="")
    line8 = db.Column(db.String(150), default="")

class Schedule(db.Model):#database model for timetable system, practically the bare minimum for recreating the smshs timetable
    id = db.Column(db.Integer, primary_key=True)
    week = db.Column(db.String(1), nullable=False)
    day_of_week = db.Column(db.String(10), nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    line_number = db.Column(db.Integer, nullable=False)

@login_manager.user_loader#allows logged in user to navigate the application, spits out a session id based on the users id, checks against db, and lets the user get on with their day
def load_user(user_id):
    return db.session.get(User, int(user_id))

from flask import render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required

@app.route('/login', methods=['GET', 'POST'])#login form
def login():
    if request.method == 'POST':#collects username and password from the form
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()#if the password and username match eachother in database, let user login to their account
        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))#if successful, loads dashboard
        else:#if not, failed login
            flash('Login Unsuccessful. Please check username and password', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():#register route for making an account
    if request.method == 'POST':#collects username and password
        username = request.form.get('username')
        password = request.form.get('password')
        existing_user = User.query.filter_by(username=username).first()#function checks if the username is already taken in the database
        if existing_user:#if it is, rejects new username and prompts to try again
            flash('That username is already taken. Please choose a different one.', 'danger')
            return redirect(url_for('register'))
        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')#encrypts password
        new_user = User(username=username, password=hashed_password)
        db.session.add(new_user)#saves the new users information to the database
        db.session.commit()
        flash('Your account has been created! You can now log in.', 'success')
        return redirect(url_for('login'))#redirects user to login
    return render_template('register.html')

@app.route('/profile', methods=['GET', 'POST'])#profile route
@login_required#locked behind login (authentication required)
def profile():
    if request.method == 'POST':#form that allows the user to input their individual classes into the system's database
        current_user.line1 = request.form.get('line1')
        current_user.line2 = request.form.get('line2')
        current_user.line3 = request.form.get('line3')
        current_user.line4 = request.form.get('line4')
        current_user.line5 = request.form.get('line5')
        current_user.line6 = request.form.get('line6')
        current_user.line7 = request.form.get('line7')
        current_user.line8 = request.form.get('line8')
        db.session.commit()
        flash('Profile classes updated successfully!', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html')

@app.route('/dashboard')#route for dashboard
@login_required#locked behind login (authentication required)
def dashboard():
    return render_template('dashboard.html')

@app.route('/logout')#logout route
@login_required#locked behind login (authentication required)
def logout():
    logout_user()#pretty self explanatory what this does
    return redirect(url_for('login'))

@app.route('/today-timetable')#route for viewing the day's timetable
@login_required#locked behind login (authentication required)
def today_timetable():#collects the time, day, week using the time module
    now = datetime.now()
    current_day = now.strftime('%A')
    current_time = now.time()
    week_number = now.isocalendar()[1] 
    current_week = 'B' if (week_number % 2 == 0) else 'A'#checks what week it is using the number of the week (may have to be altered depending on when the school year/term starts)
    user_lines = { #stores the users classes, pulling them from the database
        1: current_user.line1, 2: current_user.line2, 3: current_user.line3, 4: current_user.line4,
        5: current_user.line5, 6: current_user.line6, 7: current_user.line7, 8: current_user.line8
    }
    today_slots = Schedule.query.filter_by(#gathers the day of the week and the week for display
        day_of_week=current_day, 
        week=current_week
    ).order_by(Schedule.start_time).all()#orders the periods by the earliest to latest
    display_schedule = []
    current_class_now = "Free Period / No Class"#defaults to this if time is outside the parameters
    for slot in today_slots:#for each period in the day
        subject_name = user_lines.get(slot.line_number) or "Free Period"#displays the start time, end time, line and class by pulling the variables and calculations from the database
        slot_data = {
            'start': slot.start_time.strftime('%I:%M %p'),
            'end': slot.end_time.strftime('%I:%M %p'),
            'line': slot.line_number,
            'subject': subject_name,
            'is_current': False#checks whether the period is happening as of now for the live line module
        }
        if slot.start_time <= current_time <= slot.end_time:#if the time is within the parameters, displays the line in the live line module
            slot_data['is_current'] = True
            current_class_now = subject_name
        display_schedule.append(slot_data)
    return render_template(
        'timetable.html', 
        schedule=display_schedule, 
        current_class=current_class_now,
        day=f"{current_day} (Week {current_week})"
    )

@app.route('/tourhub')#tourpage route
@login_required#locked behind login (Authentication required)
def tourhub():
    return render_template('tourhub.html')#pulls the tourhub html

@app.route('/smshs')#school map route
@login_required#locked behind login (Authentication required)
def smshs():
    return render_template('smshs.html')#pulls the school map html

@app.route('/classlocations')#class location page route
@login_required#locked behing login (Authentication required)
def classlocations():
    return render_template('classlocations.html')#pulls the class location html

@app.route('/class-locations')#stores the data of class buildings and locations
@login_required#locked behind login Authentication required
def class_locations():
    #contains main location of classes, small limitation is if you have math in the tech center or physics in the tech center, ect. basically, classes can only have one location with this design
    building_map = {
        'english': 'E-Block, Upper',
        'music': 'VG-Block, Lower',
        'math': 'S-Block, Upper',
        'science': 'TC-Block, Lower',
        'chemistry': 'E-Block, Lower',
        'history': 'S-Block, Upper',
        'geography': 'S-Block, Upper',
        'art': 'VG-Block, Upper',
        'pe': 'E-Block, Upper',
        'enterprise computing': 'TC-Block, Upper',
        'multimedia': 'TC-Block, Upper',
        'software engineering': 'TC-Block, Upper',
        'physics': 'E-Block, lower',
        'biology': 'E-Block, lower',
        'engineering studies': 'TC-Block, Upper',
        'business studies': 'S-Block, Lower',
        'modern history': 'S-Block, Lower',
        'ancient history': 'S-Block, Lower',
        'photography': 'B-Block, Lower',
        'woodwork': 'B-Block, Lower',
        'pdhpe': 'B-Block, Upper',
        'food tech': 'VG-Block, Lower',
        'society and culture': 'S-Block, Upper',
        'dance': 'VG-Block, Upper',
        'drama': 'VG-Block, Upper',
        'free': 'Learning Center, Lower'
    }
    now = datetime.now()#pulls the time, date and week data and calculates the week using the literal week number
    current_day = now.strftime('%A')
    week_number = now.isocalendar()[1] 
    current_week = 'B' if (week_number % 2 == 0) else 'A'
    user_lines = {#pulls users classes from the database
        1: current_user.line1, 2: current_user.line2, 3: current_user.line3, 4: current_user.line4,
        5: current_user.line5, 6: current_user.line6, 7: current_user.line7, 8: current_user.line8
    }#checks how many classes the page needs to display by checking how many periods are in the day through various calculations
    today_slots = Schedule.query.filter_by(
        day_of_week=current_day, 
        week=current_week
    ).order_by(Schedule.start_time).all()#orders by earliest to latest
    location_schedule = []
    for slot in today_slots:#checks the subject name, filters it, and matches it to a location based on the data entered above
        subject_name = user_lines.get(slot.line_number) or "Free Period"#if there's nothing then a free period is displayed
        assigned_location = "Unknown / No Location Found"#default value of assigned location
        if subject_name != "Free Period":#checks the class name, filters it, checks for it in the data above, and matches it to a location
            clean_subject = subject_name.lower()
            for keyword, location_name in building_map.items():
                if keyword in clean_subject:
                    assigned_location = location_name
                    break
        else:#if free, default to learning center
            assigned_location = "Learning Center, Lower"
        location_schedule.append({
            'start': slot.start_time.strftime('%I:%M %p'),#pull start, end, subject, and location for display in html
            'end': slot.end_time.strftime('%I:%M %p'),
            'subject': subject_name,
            'location': assigned_location
        })
    return render_template('classlocations.html', schedule=location_schedule, day=f"{current_day} (Week {current_week})")


#building viewing route, the page that displays whether you have a class in the building when the button for it is clicked on the map
@app.route('/building/<block_name>')
@login_required#locked behind login (Authentication required)
def building_view(block_name):
    clean_block = block_name.upper().strip()#checks the subjects for keywords so that it doesn't have to scan 50 different things to find specifically "English Advanced"
    block_assignments = {#each block contains classes where they MAINLY take place inside of
        'E-BLOCK': ['english', 'chemistry', 'pe', 'physics', 'biology'],
        'VG-BLOCK': ['music', 'art', 'food tech', 'dance', 'drama'],
        'S-BLOCK': ['math', 'history', 'geography', 'business studies', 'modern history', 'ancient history', 'society and culture'],
        'TC-BLOCK': ['science', 'enterprise computing', 'multimedia', 'software engineering', 'engineering studies'],
        'B-BLOCK': ['photography', 'woodwork', 'pdhpe'],
        'CAFE': [], #white buttoned facilities have blank class lists
        'MPC': [],
        'LIBRARY': [],
        'LEARNING-CENTER': ['free']
    }
    target_subjects = block_assignments.get(clean_block, [])
    #calculates the date and figures out what week it is through the literal number of week that it is
    now = datetime.now()#seen this before
    current_day = now.strftime('%A')
    week_number = now.isocalendar()[1]
    current_week = 'B' if (week_number % 2 == 0) else 'A'
    user_lines = {
        1: current_user.line1, 2: current_user.line2, 3: current_user.line3, 4: current_user.line4,
        5: current_user.line5, 6: current_user.line6, 7: current_user.line7, 8: current_user.line8
    }
    today_slots = Schedule.query.filter_by(day_of_week=current_day, week=current_week).all()#checks how many slots are in the day
    has_class_here_today = False#default value
    matching_classes_found = []
    for slot in today_slots:
        subject_name = user_lines.get(slot.line_number)#pulls subject name from users.db
        if subject_name:#if not empty
            clean_subject = subject_name.lower().strip()
            for keyword in target_subjects:
                if keyword in clean_subject:
                    has_class_here_today = True#if the subject is in the list of classes the block hosts, then it will display as 'has class here today'
                    matching_classes_found.append({
                        'time': slot.start_time.strftime('%I:%M %p'),#pulls data to display
                        'subject': subject_name
                    })
                    break
    building_descriptions = {#descriptions that are pulled from here to display in the building_template.html
        'E-BLOCK': 'Eason block, the upstairs, home to all of the literature studies available at St Marys Senior, with the staffroom being (upstairs), the lower portion of the Eason block being dedicated to scientific studies such as physics, biology, and chemistry, the staffroom located on the (lower) portion of the building.',
        'VG-BLOCK': 'The VG block is home to the Creative portion of studies at SMSHS, being home to the music rooms, dance studios, art studios, and culinary areas, students can undertake music studies, food technology, visual arts, dance, or drama within this block. The CAPA staffroom is located on the (lower) portion of the building.',
        'S-BLOCK': 'S Block may be the most versatile block in SMSHS, being home to many studies such as mathematics, modern and ancient history, social studies (Society and culture) and the languages hub being located in the upper half, S Block has it all. The maths staffroom is located in the upper portion as is the Languages of the earth staffroom and the office on the lower half.',
        'TC-BLOCK': 'The tech center is the ultimate place to study technology in SMSHS, home to classrooms with much space to run wild in the technological space, with multiple computer labs and science labs on the upper and lower floors. The TAS Staffroom is located on the upperhalf of the building.',
        'B-BLOCK': 'B Block is half photography, half woodwork, with pdhpe taking presidence on top. The lower floor of the building has a photography room, creative art room, and a dark room (scary), before splitting into a woodwork facility, smellable across the whole school. The upper portion is home to the PDHPE staffroom and is where textiles is taught',
        'CAFE': 'The school canteen and main dining area, open during recess and lunch breaks for students.',
        'MPC': 'The Multi-Purpose Centre used for whole-school assemblies, indoor sporting events, and examination, as well as being utilised in many protests at the moment against its outdated architectural style...',
        'LIBRARY': 'Quiet study space offering access to books, digital research assets, and printing capabilities. Study rooms are on offer which you can book at the front desk with a school ID.',
        'LEARNING-CENTER': 'Dedicated senior study environment where students can focus during their free study periods. Students are allowed to eat in the LC and collaboration is encouraged in an attempt to raise everyone up.'
    }
    description_text = building_descriptions.get(clean_block, "Oepsie Woepsie, someone made a boo boo")#debugging default
    return render_template(
        'building_template.html',
        title=clean_block.replace('-', ' '),
        description=description_text,
        has_class=has_class_here_today,
        matched_classes=matching_classes_found,
        day_context=f"{current_day} (Week {current_week})"
    )

# Home page route
@app.route('/')
def home():
    return render_template('login.html')#simply sets login.html as the homepage

if __name__ == '__main__':
    with app.app_context():
        db.create_all()#creates the db file if the lad has been misplaced or deleted since last use
        if Schedule.query.count() == 0:#you wouldn't believe hwo much of a pain this thing was to type out
            monday_a_p1 = Schedule(week = 'A', day_of_week='Monday', start_time=time(8, 20), end_time=time(9, 40), line_number=6)
            monday_a_p2 = Schedule(week = 'A', day_of_week='Monday', start_time=time(10, 10), end_time=time(11, 30), line_number=4)
            monday_a_p3 = Schedule(week = 'A', day_of_week='Monday', start_time=time(11, 30), end_time=time(12, 50), line_number=1)
            monday_a_p4 = Schedule(week = 'A', day_of_week='Monday', start_time=time(13, 20), end_time=time(14, 40), line_number=5)
            monday_a_p5 = Schedule(week = 'A', day_of_week='Monday', start_time=time(14, 40), end_time=time(16, 00), line_number=8)
            tuesday_a_p1 = Schedule(week = 'A', day_of_week='Tuesday', start_time=time(8, 20), end_time=time(9, 40), line_number=1)
            tuesday_a_p2 = Schedule(week = 'A', day_of_week='Tuesday', start_time=time(10, 10), end_time=time(11, 30), line_number=6)
            tuesday_a_p3 = Schedule(week = 'A', day_of_week='Tuesday', start_time=time(11, 30), end_time=time(12, 50), line_number=7)
            tuesday_a_p4 = Schedule(week = 'A', day_of_week='Tuesday', start_time=time(13, 20), end_time=time(14, 40), line_number=3)
            tuesday_a_p5 = Schedule(week = 'A', day_of_week='Tuesday', start_time=time(14, 40), end_time=time(16, 00), line_number=4)
            wednesday_a_p1 = Schedule(week = 'A', day_of_week='Wednesday', start_time=time(8, 20), end_time=time(9, 40), line_number=7)
            wednesday_a_p2 = Schedule(week = 'A', day_of_week='Wednesday', start_time=time(10, 10), end_time=time(11, 30), line_number=5)
            wednesday_a_p3 = Schedule(week = 'A', day_of_week='Wednesday', start_time=time(11, 30), end_time=time(12, 50), line_number=2)
            wednesday_a_p4 = Schedule(week = 'A', day_of_week='Wednesday', start_time=time(13, 20), end_time=time(14, 40), line_number=3)
            wednesday_a_p5 = Schedule(week = 'A', day_of_week='Wednesday', start_time=time(14, 40), end_time=time(16, 00), line_number=8)
            thursday_a_p1 = Schedule(week = 'A', day_of_week='Thursday', start_time=time(8, 20), end_time=time(9, 40), line_number=4)
            thursday_a_p2 = Schedule(week = 'A', day_of_week='Thursday', start_time=time(10, 10), end_time=time(11, 30), line_number=1)
            thursday_a_p3 = Schedule(week = 'A', day_of_week='Thursday', start_time=time(11, 30), end_time=time(12, 50), line_number=6)
            thursday_a_p4 = Schedule(week = 'A', day_of_week='Thursday', start_time=time(13, 20), end_time=time(14, 40), line_number=2)
            thursday_a_p5 = Schedule(week = 'A', day_of_week='Thursday', start_time=time(14, 40), end_time=time(16, 00), line_number=8)
            friday_a_p1 = Schedule(week = 'A', day_of_week='Friday', start_time=time(8, 20), end_time=time(9, 40), line_number=3)
            friday_a_p2 = Schedule(week = 'A', day_of_week='Friday', start_time=time(10, 10), end_time=time(11, 30), line_number=2)
            friday_a_p3 = Schedule(week = 'A', day_of_week='Friday', start_time=time(11, 30), end_time=time(12, 50), line_number=5)
            friday_a_p4 = Schedule(week = 'A', day_of_week='Friday', start_time=time(13, 20), end_time=time(14, 40), line_number=7)
            friday_a_p5 = Schedule(week = 'A', day_of_week='Friday', start_time=time(14, 40), end_time=time(16, 00), line_number=8)
            monday_b_p1 = Schedule(week = 'B', day_of_week='Monday', start_time=time(8, 20), end_time=time(9, 40), line_number=4)
            monday_b_p2 = Schedule(week = 'B', day_of_week='Monday', start_time=time(10, 10), end_time=time(11, 30), line_number=6)
            monday_b_p3 = Schedule(week = 'B', day_of_week='Monday', start_time=time(11, 30), end_time=time(12, 50), line_number=1)
            monday_b_p4 = Schedule(week = 'B', day_of_week='Monday', start_time=time(13, 20), end_time=time(14, 40), line_number=5)
            monday_b_p5 = Schedule(week = 'B', day_of_week='Monday', start_time=time(14, 40), end_time=time(16, 00), line_number=8)
            tuesday_b_p1 = Schedule(week = 'B', day_of_week='Tuesday', start_time=time(8, 20), end_time=time(9, 40), line_number=3)
            tuesday_b_p2 = Schedule(week = 'B', day_of_week='Tuesday', start_time=time(10, 10), end_time=time(11, 30), line_number=7)
            tuesday_b_p3 = Schedule(week = 'B', day_of_week='Tuesday', start_time=time(11, 30), end_time=time(12, 50), line_number=6)
            tuesday_b_p4 = Schedule(week = 'B', day_of_week='Tuesday', start_time=time(13, 20), end_time=time(14, 40), line_number=4)
            tuesday_b_p5 = Schedule(week = 'B', day_of_week='Tuesday', start_time=time(14, 40), end_time=time(16, 00), line_number=1)
            wednesday_b_p1 = Schedule(week = 'B', day_of_week='Wednesday', start_time=time(8, 20), end_time=time(9, 40), line_number=5)
            wednesday_b_p2 = Schedule(week = 'B', day_of_week='Wednesday', start_time=time(10, 10), end_time=time(11, 30), line_number=2)
            wednesday_b_p3 = Schedule(week = 'B', day_of_week='Wednesday', start_time=time(11, 30), end_time=time(12, 50), line_number=7)
            wednesday_b_p4 = Schedule(week = 'B', day_of_week='Wednesday', start_time=time(13, 20), end_time=time(14, 40), line_number=3)
            wednesday_b_p5 = Schedule(week = 'B', day_of_week='Wednesday', start_time=time(14, 40), end_time=time(16, 00), line_number=8)
            thursday_b_p1 = Schedule(week = 'B', day_of_week='Thursday', start_time=time(8, 20), end_time=time(9, 40), line_number=2)
            thursday_b_p2 = Schedule(week = 'B', day_of_week='Thursday', start_time=time(10, 10), end_time=time(11, 30), line_number=1)
            thursday_b_p3 = Schedule(week = 'B', day_of_week='Thursday', start_time=time(11, 30), end_time=time(12, 50), line_number=4)
            thursday_b_p4 = Schedule(week = 'B', day_of_week='Thursday', start_time=time(13, 20), end_time=time(14, 40), line_number=6)
            thursday_b_p5 = Schedule(week = 'B', day_of_week='Thursday', start_time=time(14, 40), end_time=time(16, 00), line_number=8)
            friday_b_p1 = Schedule(week = 'B', day_of_week='Friday', start_time=time(8, 20), end_time=time(9, 40), line_number=7)
            friday_b_p2 = Schedule(week = 'B', day_of_week='Friday', start_time=time(10, 10), end_time=time(11, 30), line_number=3)
            friday_b_p3 = Schedule(week = 'B', day_of_week='Friday', start_time=time(11, 30), end_time=time(12, 50), line_number=5)
            friday_b_p4 = Schedule(week = 'B', day_of_week='Friday', start_time=time(13, 20), end_time=time(14, 40), line_number=2)
            friday_b_p5 = Schedule(week = 'B', day_of_week='Friday', start_time=time(14, 40), end_time=time(16, 00), line_number=8)#very long line coming up
            db.session.add_all([monday_a_p1, monday_a_p2, monday_a_p3, monday_a_p4, monday_a_p5, tuesday_a_p1, tuesday_a_p2, tuesday_a_p3, tuesday_a_p4, tuesday_a_p5, wednesday_a_p1, wednesday_a_p2, wednesday_a_p3, wednesday_a_p4, wednesday_a_p5, thursday_a_p1, thursday_a_p2, thursday_a_p3, thursday_a_p4, thursday_a_p5, friday_a_p1, friday_a_p2, friday_a_p3, friday_a_p4, friday_a_p5, monday_b_p1, monday_b_p2, monday_b_p3, monday_b_p4, monday_b_p5, tuesday_b_p1, tuesday_b_p2, tuesday_b_p3, tuesday_b_p4, tuesday_b_p5, wednesday_b_p1, wednesday_b_p2, wednesday_b_p3, wednesday_b_p4, wednesday_b_p5, thursday_b_p1, thursday_b_p2, thursday_b_p3, thursday_b_p4, thursday_b_p5, friday_b_p1, friday_b_p2, friday_b_p3, friday_b_p4, friday_b_p5])
            db.session.commit()#this code is here so that even if the users.db is deleted, this data will always be implemented into the database when it is created whenever this file is run
    app.run(debug=True)