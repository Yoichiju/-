from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import (
    StringField, IntegerField, TextAreaField, FloatField, SelectField,
    PasswordField, SubmitField, BooleanField
)
from wtforms.validators import DataRequired, Email, NumberRange
from markupsafe import Markup
import uuid
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key'

USERS = []
BOOKS = []
OFFERS = []
ORDERS = []
ORDER_ITEMS = []
NOTIFICATIONS = []
PAYMENTS = []

def find_user_by_id(user_id):
    return next((u for u in USERS if u['id'] == user_id), None)

def find_user_by_email(email):
    return next((u for u in USERS if u['email'] == email), None)

def find_book_by_id(book_id):
    return next((b for b in BOOKS if b['id'] == book_id), None)

def find_offer_by_id(offer_id):
    return next((o for o in OFFERS if o['id'] == offer_id), None)

def find_order_by_id(order_id):
    return next((o for o in ORDERS if o['id'] == order_id), None)

class User(UserMixin):
    def __init__(self, email, name, phone, address, role, password):
        self.id = str(uuid.uuid4())
        self.email = email
        self.name = name
        self.phone = phone
        self.address = address
        self.role = role
        self.password = password
        self.balance = 0.0

    def get_id(self):
        return self.id

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    user_dict = find_user_by_id(user_id)
    if user_dict:
        u = User(
            user_dict['email'],
            user_dict['name'],
            user_dict.get('phone', ''),
            user_dict.get('address', ''),
            user_dict['role'],
            user_dict['password']
        )
        u.id = user_dict['id']
        u.balance = user_dict.get('balance', 0.0)
        return u
    return None

class RegisterForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired()])
    name = StringField('Имя', validators=[DataRequired()])
    phone = StringField('Телефон')
    address = TextAreaField('Адрес')
    role = SelectField('Роль', choices=[
        ('buyer', 'Покупатель'),
        ('seller', 'Продавец'),
        ('admin', 'Администратор')
    ])
    password = PasswordField('Пароль', validators=[DataRequired()])
    submit = SubmitField('Зарегистрироваться')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired()])
    password = PasswordField('Пароль', validators=[DataRequired()])
    remember = BooleanField('Запомнить меня')
    submit = SubmitField('Войти')


class BookForm(FlaskForm):
    title = StringField('Название книги', validators=[DataRequired()])
    author = StringField('Автор', validators=[DataRequired()])
    year = IntegerField('Год издания', validators=[NumberRange(min=-1000, max=2100)])
    isbn = StringField('ISBN')
    publisher = StringField('Издательство')
    description = TextAreaField('Описание')
    condition = SelectField('Состояние', choices=[('new', 'Новая'), ('used', 'Б/у'), ('collector', 'Коллекционная')])
    price = FloatField('Цена (₽)', validators=[DataRequired(), NumberRange(min=0.01)])
    quantity = IntegerField('Количество', validators=[DataRequired(), NumberRange(min=1, max=100)])
    submit = SubmitField('Добавить книгу и предложение')

class OrderForm(FlaskForm):
    quantity = IntegerField('Количество', validators=[DataRequired(), NumberRange(min=1, max=10)])
    submit = SubmitField('Добавить в заказ')

class PayForm(FlaskForm):
    amount = FloatField('Сумма выплаты (₽)', validators=[DataRequired(), NumberRange(min=0.01)])
    submit = SubmitField('Выполнить выплату')

@app.route('/')
def index():
    return render_template(
        'index.html',
        stats_books=len(BOOKS),
        stats_offers=len([o for o in OFFERS if o['status'] == 'active']),
        stats_orders=len(ORDERS)
    )

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if find_user_by_email(form.email.data):
            flash(Markup('Пользователь с таким email уже существует. <a href="%s">Войти?</a>' % url_for('login')))
            return redirect(url_for('register'))
        user = User(form.email.data, form.name.data, form.phone.data, form.address.data, form.role.data, form.password.data)
        USERS.append({
            'id': user.id, 'email': user.email, 'name': user.name, 'phone': user.phone,
            'address': user.address, 'role': user.role, 'password': user.password, 'balance': 0.0
        })
        flash('Регистрация успешна!')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user_dict = find_user_by_email(form.email.data)
        if user_dict and user_dict['password'] == form.password.data:
            user = load_user(user_dict['id'])
            login_user(user, remember=form.remember.data)
            return redirect(url_for('index'))
        flash('Неправильный email или пароль.')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли.')
    return redirect(url_for('index'))

@app.route('/catalog')
def catalog():
    offers = [o for o in OFFERS if o['status'] == 'active']
    grouped = {}
    for o in offers:
        book = find_book_by_id(o['book_id'])
        if not book:
            continue
        grouped.setdefault(book['id'], {'book': book, 'offers': []})
        grouped[book['id']]['offers'].append(o)
    return render_template('catalog.html', books_with_offers=list(grouped.values()))

@app.route('/book/<book_id>')
def book_detail(book_id):
    book = find_book_by_id(book_id)
    if not book:
        flash('Книга не найдена.')
        return redirect(url_for('catalog'))
    offers = [o for o in OFFERS if o['book_id'] == book_id and o['status'] == 'active']
    return render_template('book_detail.html', book=book, offers=offers)

@app.route('/my_profile')
@login_required
def my_profile():
    user = find_user_by_id(current_user.id)
    if not user:
        flash('Пользователь не найден.')
        return redirect(url_for('index'))
    if user['role'] == 'seller':
        offers = [o for o in OFFERS if o['seller_id'] == user['id']]
        payments = [p for p in PAYMENTS if p['seller_id'] == user['id']]
        return render_template('my_profile.html', user=user, offers=offers, payments=payments, is_seller=True)
    orders = [o for o in ORDERS if o['buyer_id'] == user['id']]
    notifications = [n for n in NOTIFICATIONS if n['user_id'] == user['id']]
    return render_template('my_profile.html', user=user, orders=orders, notifications=notifications, is_seller=False)

@app.route('/add_book', methods=['GET', 'POST'])
@login_required
def add_book():
    if current_user.role != 'seller':
        flash('Только продавец может добавлять книги.')
        return redirect(url_for('index'))
    form = BookForm()
    if form.validate_on_submit():
        book_id = str(uuid.uuid4())
        BOOKS.append({
            'id': book_id,
            'title': form.title.data,
            'author': form.author.data,
            'year': form.year.data,
            'isbn': form.isbn.data,
            'publisher': form.publisher.data,
            'description': form.description.data,
            'condition': form.condition.data,
            'genre': form.condition.data
        })
        OFFERS.append({
            'id': str(uuid.uuid4()),
            'seller_id': current_user.id,
            'book_id': book_id,
            'price': form.price.data,
            'quantity': form.quantity.data,
            'status': 'active'
        })
        flash('Книга и предложение добавлены.')
        return redirect(url_for('catalog'))
    return render_template('add_book.html', form=form)

@app.route('/create_order/<offer_id>', methods=['GET', 'POST'])
@login_required
def create_order(offer_id):
    if current_user.role == 'seller':
        flash('Продавец не может оформлять заказы.')
        return redirect(url_for('catalog'))
    offer = find_offer_by_id(offer_id)
    if not offer or offer['status'] != 'active':
        flash('Предложение не найдено.')
        return redirect(url_for('catalog'))
    book = find_book_by_id(offer['book_id'])
    if not book:
        flash('Книга не найдена.')
        return redirect(url_for('catalog'))
    form = OrderForm()
    if form.validate_on_submit():
        qty = form.quantity.data
        if qty > offer['quantity']:
            flash(f'Недостаточно экземпляров: доступно {offer["quantity"]}.')
            return redirect(url_for('create_order', offer_id=offer_id))
        order_id = str(uuid.uuid4())
        ORDERS.append({
            'id': order_id,
            'buyer_id': current_user.id,
            'created_at': datetime.now(),
            'total_price': offer['price'] * qty,
            'status': 'created'
        })
        ORDER_ITEMS.append({
            'id': str(uuid.uuid4()),
            'order_id': order_id,
            'offer_id': offer_id,
            'quantity': qty
        })
        offer['quantity'] -= qty
        if offer['quantity'] <= 0:
            offer['status'] = 'sold'
        NOTIFICATIONS.append({
            'id': str(uuid.uuid4()),
            'user_id': offer['seller_id'],
            'type': 'new_order',
            'message': f'Заказ на книгу <b>{book["title"]}</b> от <b>{current_user.name}</b>.',
            'created_at': datetime.now(),
            'read': False
        })
        flash('Заказ оформлен.')
        return redirect(url_for('my_profile'))
    return render_template('create_order.html', book=book, offer=offer, form=form)

@app.route('/order/<order_id>')
@login_required
def order_detail(order_id):
    order = find_order_by_id(order_id)
    if not order or order['buyer_id'] != current_user.id:
        flash('Заказ не найден.')
        return redirect(url_for('my_profile'))
    items = [oi for oi in ORDER_ITEMS if oi['order_id'] == order_id]
    detailed = []
    for item in items:
        offer = find_offer_by_id(item['offer_id'])
        if not offer:
            continue
        book = find_book_by_id(offer['book_id'])
        if book:
            detailed.append({
                'book': book,
                'offer': offer,
                'quantity': item['quantity'],
                'price': offer['price'] * item['quantity']
            })
    return render_template('order_detail.html', order=order, items=detailed)

@app.route('/admin/pay/<seller_id>', methods=['GET', 'POST'])
@login_required
def admin_pay(seller_id):
    if current_user.role != 'admin':
        flash('Только администратор!')
        return redirect(url_for('index'))
    seller = find_user_by_id(seller_id)
    if not seller or seller['role'] != 'seller':
        flash('Продавец не найден.')
        return redirect(url_for('my_profile'))
    form = PayForm()
    if form.validate_on_submit():
        amount = form.amount.data
        seller['balance'] = seller.get('balance', 0.0) + amount
        PAYMENTS.append({
            'id': str(uuid.uuid4()),
            'seller_id': seller_id,
            'amount': amount,
            'created_at': datetime.now(),
            'status': 'paid'
        })
        NOTIFICATIONS.append({
            'id': str(uuid.uuid4()),
            'user_id': seller_id,
            'type': 'payment',
            'message': f'Выплата <b>{amount} ₽</b> от администратора.',
            'created_at': datetime.now(),
            'read': False
        })
        flash('Выплата проведена.')
        return redirect(url_for('my_profile'))
    return render_template('admin_pay.html', seller=seller, form=form)

def init_data():
    if USERS:
        return

    admin = User('admin@bookstore.local', 'Админ', '', '', 'admin', '123')
    USERS.append({'id': admin.id, 'email': admin.email, 'name': admin.name, 'phone': '', 'address': '', 'role': admin.role, 'password': admin.password, 'balance': 0.0})

    seller = User('seller@bookstore.local', 'Мария Иванова', '+7 999 123 45 67', 'Москва, ул. Книжная', 'seller', '123')
    USERS.append({'id': seller.id, 'email': seller.email, 'name': seller.name, 'phone': seller.phone, 'address': seller.address, 'role': seller.role, 'password': seller.password, 'balance': 500.0})

    sample_books = [
        ("Мастер и Маргарита", "М. Булгаков", 1967, "Классика", "Мистический роман о добре и зле."),
        ("Преступление и наказание", "Ф. Достоевский", 1866, "Классика", "Философский роман о выборе и совести."),
        ("Анна Каренина", "Л. Толстой", 1877, "Классика", "Роман о любви, семье и обществе."),
        ("451° по Фаренгейту", "Р. Брэдбери", 1953, "Фантастика", "Антиутопия о судьбе книг."),
        ("Шерлок Холмс", "А. Конан Дойл", 1892, "Детектив", "Классические детективные истории."),
        ("Мир Софии", "Ю. Г. Гаардер", 1991, "Философия", "Введение в историю философии."),
        ("Война и мир", "Л. Толстой", 1869, "Классика", "Эпопея о войне, мире и судьбах людей."),
        ("Идиот", "Ф. Достоевский", 1869, "Классика", "История князя Мышкина и общества."),
        ("Братья Карамазовы", "Ф. Достоевский", 1880, "Классика", "Роман о вере, семье и нравственном выборе."),
        ("Евгений Онегин", "А. Пушкин", 1833, "Поэзия", "Роман в стихах о русском обществе."),
        ("Герой нашего времени", "М. Лермонтов", 1840, "Классика", "Психологический роман о Печорине."),
        ("Отцы и дети", "И. Тургенев", 1862, "Классика", "Роман о конфликте поколений."),
        ("Тихий Дон", "М. Шолохов", 1928, "Классика", "Эпопея о казачьей жизни и войне."),
        ("Доктор Живаго", "Б. Пастернак", 1957, "Классика", "Роман о судьбе интеллигенции."),
        ("Мертвые души", "Н. Гоголь", 1842, "Классика", "Сатирическая поэма о России."),
        ("Ревизор", "Н. Гоголь", 1836, "Классика", "Комедия о чиновничьем страхе."),
        ("Двенадцать стульев", "Ильф и Петров", 1928, "Сатира", "Авантюрный роман о поиске сокровищ."),
        ("Золотой теленок", "Ильф и Петров", 1931, "Сатира", "Продолжение приключений Остапа Бендера."),
        ("Человек-амфибия", "А. Беляев", 1928, "Фантастика", "Научно-фантастический роман о Гуттиэре."),
        ("Аэлита", "А. Толстой", 1923, "Фантастика", "Путешествие на Марс и революция."),
        ("Пикник на обочине", "А. и Б. Стругацкие", 1972, "Фантастика", "Фантастика о Зоне и артефактах."),
        ("Трудно быть богом", "А. и Б. Стругацкие", 1964, "Фантастика", "История наблюдателя в чужом мире."),
        ("Обитаемый остров", "А. и Б. Стругацкие", 1969, "Фантастика", "Антиутопия о планете Саракш."),
        ("Солярис", "С. Лем", 1961, "Фантастика", "Философский роман о контакте с иным разумом."),
        ("Кибериада", "С. Лем", 1965, "Фантастика", "Сборник фантастических историй."),
        ("Страна багровых туч", "А. и Б. Стругацкие", 1959, "Фантастика", "Роман о космической экспедиции."),
        ("Ночь в Лиссабоне", "Э. М. Ремарк", 1962, "Классика", "Роман о бегстве и надежде."),
        ("Три товарища", "Э. М. Ремарк", 1936, "Классика", "Роман о дружбе и любви после войны."),
        ("На западном фронте без перемен", "Э. М. Ремарк", 1929, "Классика", "Антивоенный роман о фронте."),
        ("Унесённые ветром", "М. Митчелл", 1936, "Классика", "История Скарлетт О'Хары."),
        ("Джейн Эйр", "Ш. Бронте", 1847, "Классика", "Готический роман о силе характера."),
        ("Грозовой перевал", "Э. Бронте", 1847, "Классика", "Тёмная история любви и мести."),
        ("Гордость и предубеждение", "Дж. Остин", 1813, "Классика", "Роман о любви и обществе."),
        ("Гарри Поттер и философский камень", "Дж. Роулинг", 1997, "Фэнтези", "Начало истории о Хогвартсе."),
        ("Гарри Поттер и тайная комната", "Дж. Роулинг", 1998, "Фэнтези", "Вторая книга о мире магии."),
        ("Властелин колец: Братство кольца", "Дж. Толкин", 1954, "Фэнтези", "Начало эпопеи о Средиземье."),
        ("Хоббит", "Дж. Толкин", 1937, "Фэнтези", "Приключение Бильбо Бэггинса."),
        ("Игра престолов", "Дж. Мартин", 1996, "Фэнтези", "Первая книга цикла Песнь льда и огня."),
        ("Кладбище домашних животных", "С. Кинг", 1983, "Ужасы", "Мрачный роман о потере и страхе."),
        ("Оно", "С. Кинг", 1986, "Ужасы", "История о городском кошмаре."),
        ("Сияние", "С. Кинг", 1977, "Ужасы", "Психологический хоррор в отеле."),
        ("Марсианин", "Э. Вейер", 2011, "Фантастика", "Выживание человека на Марсе."),
        ("Атлант расправил плечи", "А. Рэнд", 1957, "Философия", "Роман о свободе и созидании."),
        ("1984", "Дж. Оруэлл", 1949, "Антиутопия", "Роман о тоталитарном будущем."),
        ("О дивный новый мир", "О. Хаксли", 1932, "Антиутопия", "Мир контролируемого счастья."),
        ("Портрет Дориана Грея", "О. Уайльд", 1890, "Классика", "Роман о красоте и морали."),
        ("Алхимик", "П. Коэльо", 1988, "Философия", "Притча о пути к мечте."),
        ("Маленький принц", "А. де Сент-Экзюпери", 1943, "Детская", "Философская сказка о дружбе."),
        ("Дюна", "Ф. Герберт", 1965, "Фантастика", "Эпопея о пустынной планете Арракис."),
        ("Фауст", "И. В. Гёте", 1808, "Классика", "Трагедия о сделке с дьяволом."),
        ("Божественная комедия", "Данте Алигьери", 1321, "Классика", "Путешествие по кругам загробного мира."),
        ("Одиссея", "Гомер", -800, "Классика", "Древнегреческий эпос о возвращении домой."),
        ("Илиада", "Гомер", -750, "Классика", "Эпос о Троянской войне."),
        ("Граф Монте-Кристо", "А. Дюма", 1844, "Классика", "История мести и справедливости."),
        ("Три мушкетёра", "А. Дюма", 1844, "Классика", "Приключения д'Артаньяна и друзей."),
        ("Дон Кихот", "М. де Сервантес", 1605, "Классика", "Роман о рыцаре и мечте."),
        ("Убийство в Восточном экспрессе", "А. Кристи", 1934, "Детектив", "Знаменитый роман о Пуаро."),
        ("Десять негритят", "А. Кристи", 1939, "Детектив", "Легендарный закрытый детектив.")
    ]

    for idx, (title, author, year, genre, description) in enumerate(sample_books, start=1):
        book_id = str(uuid.uuid4())
        BOOKS.append({
            'id': book_id,
            'title': title,
            'author': author,
            'year': year,
            'isbn': f'ISBN-{idx:04d}',
            'publisher': 'Букинистическое издание',
            'description': description,
            'condition': 'used',
            'genre': genre
        })
        OFFERS.append({
            'id': str(uuid.uuid4()),
            'seller_id': seller.id,
            'book_id': book_id,
            'price': 300 + idx * 25,
            'quantity': 1 + (idx % 3),
            'status': 'active'
        })

if __name__ == '__main__':
    init_data()
    app.run(debug=True)
