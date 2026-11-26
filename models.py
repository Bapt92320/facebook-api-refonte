from datetime import datetime
from typing import Optional
from pydantic import EmailStr
from sqlmodel import SQLModel, Field, UniqueConstraint


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nom: str
    prenom: str
    email: EmailStr = Field(unique=True, index=True)
    mot_de_passe: str
    avatar: Optional[str] = None


class Group(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nom: str
    description: Optional[str] = None
    icone: Optional[str] = None
    photo_couverture: Optional[str] = None
    type_groupe: str = Field(default="public")  # public, prive, secret
    autoriser_publications: bool = Field(default=True)
    autoriser_evenements: bool = Field(default=True)


class GroupMember(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("group_id", "user_id"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="group.id")
    user_id: int = Field(foreign_key="user.id")
    role: str = Field(default="membre")  # membre, administrateur


class Event(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    nom: str
    description: Optional[str] = None
    date_debut: datetime
    date_fin: datetime
    lieu: str
    photo_couverture: Optional[str] = None
    visibilite: str = Field(default="public")  # public, prive
    group_id: Optional[int] = Field(default=None, foreign_key="group.id")
    shopping_list_active: bool = Field(default=False)
    covoiturage_actif: bool = Field(default=False)


class EventParticipant(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("event_id", "user_id"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    user_id: int = Field(foreign_key="user.id")
    role: str = Field(default="participant")  # organisateur, participant


class DiscussionThread(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    titre: str
    group_id: Optional[int] = Field(default=None, foreign_key="group.id")
    event_id: Optional[int] = Field(default=None, foreign_key="event.id")


class ThreadMessage(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    thread_id: int = Field(foreign_key="discussionthread.id")
    author_id: int = Field(foreign_key="user.id")
    contenu: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MessageComment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    message_id: int = Field(foreign_key="threadmessage.id")
    author_id: int = Field(foreign_key="user.id")
    contenu: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PhotoAlbum(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    titre: str


class Photo(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    album_id: int = Field(foreign_key="photoalbum.id")
    author_id: int = Field(foreign_key="user.id")
    url: str
    legende: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PhotoComment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    photo_id: int = Field(foreign_key="photo.id")
    author_id: int = Field(foreign_key="user.id")
    contenu: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Poll(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    creator_id: int = Field(foreign_key="user.id")
    titre: str


class PollQuestion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    poll_id: int = Field(foreign_key="poll.id")
    texte: str


class PollOption(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    question_id: int = Field(foreign_key="pollquestion.id")
    texte: str


class PollVote(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("question_id", "user_id"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    question_id: int = Field(foreign_key="pollquestion.id")
    option_id: int = Field(foreign_key="polloption.id")
    user_id: int = Field(foreign_key="user.id")


class TicketType(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    nom: str
    montant: float
    quantite_max: int


class TicketPurchase(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ticket_type_id: int = Field(foreign_key="tickettype.id")
    nom: str
    prenom: str
    adresse_complete: str
    date_achat: datetime = Field(default_factory=datetime.utcnow)


class ShoppingItem(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("event_id", "nom"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    user_id: int = Field(foreign_key="user.id")
    nom: str
    quantite: int
    heure_arrivee: str


class Carpool(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id")
    driver_id: int = Field(foreign_key="user.id")
    lieu_depart: str
    heure_depart: datetime
    prix: float
    places_disponibles: int
    temps_max_ecart_minutes: int