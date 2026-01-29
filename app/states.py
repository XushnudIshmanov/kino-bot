from aiogram.fsm.state import StatesGroup, State

class AddMovie(StatesGroup):
    code = State()
    title = State()
    year = State()
    genre = State()
    imdb = State()
    descr = State()
    q360 = State()
    q480 = State()
    q720 = State()
    q1080 = State()

class Broadcast(StatesGroup):
    text = State()
