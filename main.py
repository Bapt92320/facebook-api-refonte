from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException
from sqlmodel import Session, select
from database import create_db_and_tables, get_session
from models import (
    User, Group, GroupMember, Event, EventParticipant,
    DiscussionThread, ThreadMessage, MessageComment,
    PhotoAlbum, Photo, PhotoComment,
    Poll, PollQuestion, PollOption, PollVote,
    TicketType, TicketPurchase, ShoppingItem, Carpool
)

app = FastAPI(
    title="My Social Networks API (Refonte Facebook)",
    version="2.0.0",
    description="API REST complète pour la refonte des services Facebook : utilisateurs, événements, groupes, discussions, albums, sondages, billetterie, shopping list et covoiturage."
)

@app.on_event("startup")
def on_startup():
    create_db_and_tables()


@app.post("/users", response_model=User, tags=["2.1 Utilisateurs"], summary="Créer un utilisateur")
def create_user(user: User, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == user.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Cet email est déjà utilisé.")
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

@app.get("/users", response_model=List[User], tags=["2.1 Utilisateurs"], summary="Lister / Rechercher des utilisateurs")
def read_users(q: Optional[str] = None, session: Session = Depends(get_session)):
    stmt = select(User)
    if q:
        stmt = stmt.where((User.nom.contains(q)) | (User.prenom.contains(q)) | (User.email.contains(q)))
    return session.exec(stmt).all()

@app.get("/users/{user_id}", response_model=User, tags=["2.1 Utilisateurs"], summary="Récupérer un utilisateur par ID")
def read_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    return user

@app.put("/users/{user_id}", response_model=User, tags=["2.1 Utilisateurs"], summary="Modifier un utilisateur")
def update_user(user_id: int, data: User, session: Session = Depends(get_session)):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    if data.email != user.email:
        if session.exec(select(User).where(User.email == data.email)).first():
            raise HTTPException(status_code=400, detail="Cet email est déjà utilisé.")
    user.nom = data.nom
    user.prenom = data.prenom
    user.email = data.email
    user.mot_de_passe = data.mot_de_passe
    user.avatar = data.avatar
    session.add(user)
    session.commit()
    session.refresh(user)
    return user

@app.delete("/users/{user_id}", tags=["2.1 Utilisateurs"], summary="Supprimer un utilisateur")
def delete_user(user_id: int, session: Session = Depends(get_session)):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    session.delete(user)
    session.commit()
    return {"message": "Utilisateur supprimé"}


@app.post("/groups", response_model=Group, tags=["2.3 Groupes"], summary="Créer un groupe")
def create_group(group: Group, admin_id: int, session: Session = Depends(get_session)):
    if group.type_groupe not in ["public", "prive", "secret"]:
        raise HTTPException(status_code=400, detail="Type invalide (public, prive, secret).")
    if not session.get(User, admin_id):
        raise HTTPException(status_code=404, detail="Administrateur introuvable.")
    session.add(group)
    session.commit()
    session.refresh(group)
    session.add(GroupMember(group_id=group.id, user_id=admin_id, role="administrateur"))
    session.commit()
    return group

@app.get("/groups", response_model=List[Group], tags=["2.3 Groupes"], summary="Lister / Rechercher des groupes")
def read_groups(q: Optional[str] = None, type_groupe: Optional[str] = None, session: Session = Depends(get_session)):
    stmt = select(Group)
    if q:
        stmt = stmt.where(Group.nom.contains(q))
    if type_groupe:
        stmt = stmt.where(Group.type_groupe == type_groupe)
    return session.exec(stmt).all()

@app.get("/groups/{group_id}", response_model=Group, tags=["2.3 Groupes"], summary="Détails d'un groupe")
def read_group(group_id: int, session: Session = Depends(get_session)):
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Groupe introuvable.")
    return group

@app.put("/groups/{group_id}", response_model=Group, tags=["2.3 Groupes"], summary="Modifier un groupe")
def update_group(group_id: int, data: Group, session: Session = Depends(get_session)):
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Groupe introuvable.")
    for key, val in data.model_dump(exclude={"id"}).items():
        setattr(group, key, val)
    session.add(group)
    session.commit()
    session.refresh(group)
    return group

@app.delete("/groups/{group_id}", tags=["2.3 Groupes"], summary="Supprimer un groupe")
def delete_group(group_id: int, session: Session = Depends(get_session)):
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Groupe introuvable.")
    session.delete(group)
    session.commit()
    return {"message": "Groupe supprimé"}

@app.post("/groups/{group_id}/members", response_model=GroupMember, tags=["2.3 Groupes"], summary="Ajouter un membre ou admin au groupe")
def add_group_member(group_id: int, user_id: int, role: str = "membre", session: Session = Depends(get_session)):
    if not session.get(Group, group_id) or not session.get(User, user_id):
        raise HTTPException(status_code=404, detail="Groupe ou utilisateur introuvable.")
    member = GroupMember(group_id=group_id, user_id=user_id, role=role)
    session.add(member)
    session.commit()
    session.refresh(member)
    return member


@app.post("/events", response_model=Event, tags=["2.2 Événements"], summary="Créer un événement (avec invitation auto si lié à un groupe)")
def create_event(event: Event, organizer_id: int, invite_all_group_members: bool = True, session: Session = Depends(get_session)):
    if not session.get(User, organizer_id):
        raise HTTPException(status_code=404, detail="Organisateur introuvable.")
    if event.group_id:
        group = session.get(Group, event.group_id)
        if not group:
            raise HTTPException(status_code=404, detail="Groupe introuvable.")
        if not group.autoriser_evenements:
            raise HTTPException(status_code=403, detail="Ce groupe n'autorise pas la création d'événements.")
    session.add(event)
    session.commit()
    session.refresh(event)

    session.add(EventParticipant(event_id=event.id, user_id=organizer_id, role="organisateur"))
    if event.group_id and invite_all_group_members:
        members = session.exec(select(GroupMember).where(GroupMember.group_id == event.group_id)).all()
        for m in members:
            if m.user_id != organizer_id:
                session.add(EventParticipant(event_id=event.id, user_id=m.user_id, role="participant"))
    session.commit()
    return event

@app.get("/events", response_model=List[Event], tags=["2.2 Événements"], summary="Lister / Rechercher des événements")
def read_events(q: Optional[str] = None, visibilite: Optional[str] = None, session: Session = Depends(get_session)):
    stmt = select(Event)
    if q:
        stmt = stmt.where((Event.nom.contains(q)) | (Event.lieu.contains(q)))
    if visibilite:
        stmt = stmt.where(Event.visibilite == visibilite)
    return session.exec(stmt).all()

@app.get("/events/{event_id}", response_model=Event, tags=["2.2 Événements"], summary="Détails d'un événement")
def read_event(event_id: int, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Événement introuvable.")
    return event

@app.put("/events/{event_id}", response_model=Event, tags=["2.2 Événements"], summary="Modifier un événement")
def update_event(event_id: int, data: Event, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Événement introuvable.")
    for key, val in data.model_dump(exclude={"id"}).items():
        setattr(event, key, val)
    session.add(event)
    session.commit()
    session.refresh(event)
    return event

@app.delete("/events/{event_id}", tags=["2.2 Événements"], summary="Supprimer un événement")
def delete_event(event_id: int, session: Session = Depends(get_session)):
    event = session.get(Event, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Événement introuvable.")
    session.delete(event)
    session.commit()
    return {"message": "Événement supprimé"}

@app.post("/events/{event_id}/participants", response_model=EventParticipant, tags=["2.2 Événements"], summary="Ajouter un participant ou organisateur")
def add_event_participant(event_id: int, user_id: int, role: str = "participant", session: Session = Depends(get_session)):
    if not session.get(Event, event_id) or not session.get(User, user_id):
        raise HTTPException(status_code=404, detail="Événement ou utilisateur introuvable.")
    part = EventParticipant(event_id=event_id, user_id=user_id, role=role)
    session.add(part)
    session.commit()
    session.refresh(part)
    return part


@app.post("/threads", response_model=DiscussionThread, tags=["2.4 Fils de discussion"], summary="Créer un fil (lié à 1 groupe OU 1 événement)")
def create_thread(thread: DiscussionThread, session: Session = Depends(get_session)):
    if bool(thread.group_id) == bool(thread.event_id):
        raise HTTPException(status_code=400, detail="Un fil doit être lié à 1 groupe OU 1 événement, mais pas les deux.")
    session.add(thread)
    session.commit()
    session.refresh(thread)
    return thread

@app.get("/threads", response_model=List[DiscussionThread], tags=["2.4 Fils de discussion"], summary="Lister / Rechercher les fils")
def read_threads(group_id: Optional[int] = None, event_id: Optional[int] = None, session: Session = Depends(get_session)):
    stmt = select(DiscussionThread)
    if group_id:
        stmt = stmt.where(DiscussionThread.group_id == group_id)
    if event_id:
        stmt = stmt.where(DiscussionThread.event_id == event_id)
    return session.exec(stmt).all()

@app.delete("/threads/{thread_id}", tags=["2.4 Fils de discussion"], summary="Supprimer un fil")
def delete_thread(thread_id: int, session: Session = Depends(get_session)):
    thread = session.get(DiscussionThread, thread_id)
    if not thread:
        raise HTTPException(status_code=404, detail="Fil introuvable.")
    session.delete(thread)
    session.commit()
    return {"message": "Fil supprimé"}

@app.post("/threads/{thread_id}/messages", response_model=ThreadMessage, tags=["2.4 Fils de discussion"], summary="Poster un message dans un fil")
def create_message(thread_id: int, author_id: int, contenu: str, session: Session = Depends(get_session)):
    if not session.get(DiscussionThread, thread_id):
        raise HTTPException(status_code=404, detail="Fil introuvable.")
    msg = ThreadMessage(thread_id=thread_id, author_id=author_id, contenu=contenu)
    session.add(msg)
    session.commit()
    session.refresh(msg)
    return msg

@app.post("/messages/{message_id}/comments", response_model=MessageComment, tags=["2.4 Fils de discussion"], summary="Commenter un message")
def create_message_comment(message_id: int, author_id: int, contenu: str, session: Session = Depends(get_session)):
    if not session.get(ThreadMessage, message_id):
        raise HTTPException(status_code=404, detail="Message introuvable.")
    com = MessageComment(message_id=message_id, author_id=author_id, contenu=contenu)
    session.add(com)
    session.commit()
    session.refresh(com)
    return com


@app.post("/albums", response_model=PhotoAlbum, tags=["2.5 Albums Photo"], summary="Créer un album associé à un événement")
def create_album(album: PhotoAlbum, session: Session = Depends(get_session)):
    if not session.get(Event, album.event_id):
        raise HTTPException(status_code=404, detail="Événement introuvable.")
    session.add(album)
    session.commit()
    session.refresh(album)
    return album

@app.get("/albums", response_model=List[PhotoAlbum], tags=["2.5 Albums Photo"], summary="Lister les albums")
def read_albums(event_id: Optional[int] = None, session: Session = Depends(get_session)):
    stmt = select(PhotoAlbum)
    if event_id:
        stmt = stmt.where(PhotoAlbum.event_id == event_id)
    return session.exec(stmt).all()

@app.post("/albums/{album_id}/photos", response_model=Photo, tags=["2.5 Albums Photo"], summary="Ajouter une photo dans un album")
def add_photo(album_id: int, author_id: int, url: str, legende: Optional[str] = None, session: Session = Depends(get_session)):
    album = session.get(PhotoAlbum, album_id)
    if not album:
        raise HTTPException(status_code=404, detail="Album introuvable.")
    part = session.exec(select(EventParticipant).where(EventParticipant.event_id == album.event_id, EventParticipant.user_id == author_id)).first()
    if not part:
        raise HTTPException(status_code=403, detail="Seul un participant de l'événement peut poster une photo.")
    photo = Photo(album_id=album_id, author_id=author_id, url=url, legende=legende)
    session.add(photo)
    session.commit()
    session.refresh(photo)
    return photo

@app.post("/photos/{photo_id}/comments", response_model=PhotoComment, tags=["2.5 Albums Photo"], summary="Commenter une photo")
def comment_photo(photo_id: int, author_id: int, contenu: str, session: Session = Depends(get_session)):
    if not session.get(Photo, photo_id):
        raise HTTPException(status_code=404, detail="Photo introuvable.")
    com = PhotoComment(photo_id=photo_id, author_id=author_id, contenu=contenu)
    session.add(com)
    session.commit()
    session.refresh(com)
    return com


@app.post("/polls", response_model=Poll, tags=["2.6 Sondages"], summary="Créer un sondage (par un organisateur)")
def create_poll(poll: Poll, session: Session = Depends(get_session)):
    org = session.exec(select(EventParticipant).where(
        EventParticipant.event_id == poll.event_id,
        EventParticipant.user_id == poll.creator_id,
        EventParticipant.role == "organisateur"
    )).first()
    if not org:
        raise HTTPException(status_code=403, detail="Seul un organisateur peut créer un sondage.")
    session.add(poll)
    session.commit()
    session.refresh(poll)
    return poll

@app.post("/polls/{poll_id}/questions", response_model=PollQuestion, tags=["2.6 Sondages"], summary="Ajouter une question au sondage")
def add_poll_question(poll_id: int, texte: str, session: Session = Depends(get_session)):
    if not session.get(Poll, poll_id):
        raise HTTPException(status_code=404, detail="Sondage introuvable.")
    q = PollQuestion(poll_id=poll_id, texte=texte)
    session.add(q)
    session.commit()
    session.refresh(q)
    return q

@app.post("/questions/{question_id}/options", response_model=PollOption, tags=["2.6 Sondages"], summary="Ajouter une réponse possible à une question")
def add_poll_option(question_id: int, texte: str, session: Session = Depends(get_session)):
    if not session.get(PollQuestion, question_id):
        raise HTTPException(status_code=404, detail="Question introuvable.")
    opt = PollOption(question_id=question_id, texte=texte)
    session.add(opt)
    session.commit()
    session.refresh(opt)
    return opt

@app.post("/questions/{question_id}/vote", response_model=PollVote, tags=["2.6 Sondages"], summary="Voter à une question (1 choix unique par participant)")
def vote_poll(question_id: int, option_id: int, user_id: int, session: Session = Depends(get_session)):
    existing = session.exec(select(PollVote).where(PollVote.question_id == question_id, PollVote.user_id == user_id)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Vous avez déjà voté pour cette question.")
    vote = PollVote(question_id=question_id, option_id=option_id, user_id=user_id)
    session.add(vote)
    session.commit()
    session.refresh(vote)
    return vote


@app.post("/ticket-types", response_model=TicketType, tags=["2.7 Billetterie"], summary="Créer un type de billet")
def create_ticket_type(ticket_type: TicketType, session: Session = Depends(get_session)):
    event = session.get(Event, ticket_type.event_id)
    if not event or event.visibilite != "public":
        raise HTTPException(status_code=400, detail="La billetterie est réservée aux événements publics.")
    session.add(ticket_type)
    session.commit()
    session.refresh(ticket_type)
    return ticket_type

@app.get("/ticket-types", response_model=List[TicketType], tags=["2.7 Billetterie"], summary="Lister les types de billets")
def read_ticket_types(event_id: Optional[int] = None, session: Session = Depends(get_session)):
    stmt = select(TicketType)
    if event_id:
        stmt = stmt.where(TicketType.event_id == event_id)
    return session.exec(stmt).all()

@app.post("/tickets/buy", response_model=TicketPurchase, tags=["2.7 Billetterie"], summary="Acheter un billet (max 1 par personne extérieure)")
def buy_ticket(purchase: TicketPurchase, session: Session = Depends(get_session)):
    tt = session.get(TicketType, purchase.ticket_type_id)
    if not tt:
        raise HTTPException(status_code=404, detail="Type de billet introuvable.")
    sold = session.exec(select(TicketPurchase).where(TicketPurchase.ticket_type_id == tt.id)).all()
    if len(sold) >= tt.quantite_max:
        raise HTTPException(status_code=400, detail="Plus de billets disponibles.")
    event_ticket_types = session.exec(select(TicketType.id).where(TicketType.event_id == tt.event_id)).all()
    already_bought = session.exec(select(TicketPurchase).where(
        TicketPurchase.ticket_type_id.in_(event_ticket_types),
        TicketPurchase.nom == purchase.nom,
        TicketPurchase.prenom == purchase.prenom,
        TicketPurchase.adresse_complete == purchase.adresse_complete
    )).first()
    if already_bought:
        raise HTTPException(status_code=400, detail="Une personne extérieure ne peut obtenir qu'un seul billet pour cet événement.")
    purchase.date_achat = datetime.utcnow()
    session.add(purchase)
    session.commit()
    session.refresh(purchase)
    return purchase


@app.post("/shopping-list", response_model=ShoppingItem, tags=["2.8 Shopping List"], summary="Ajouter un élément à apporter (unique par événement)")
def add_shopping_item(item: ShoppingItem, session: Session = Depends(get_session)):
    event = session.get(Event, item.event_id)
    if not event or not event.shopping_list_active:
        raise HTTPException(status_code=400, detail="La shopping list n'est pas activée sur cet événement.")
    dup = session.exec(select(ShoppingItem).where(ShoppingItem.event_id == item.event_id, ShoppingItem.nom == item.nom)).first()
    if dup:
        raise HTTPException(status_code=400, detail="Cet article est déjà apporté par quelqu'un d'autre.")
    session.add(item)
    session.commit()
    session.refresh(item)
    return item

@app.get("/shopping-list", response_model=List[ShoppingItem], tags=["2.8 Shopping List"], summary="Voir la shopping list d'un événement")
def read_shopping_list(event_id: int, session: Session = Depends(get_session)):
    return session.exec(select(ShoppingItem).where(ShoppingItem.event_id == event_id)).all()

@app.delete("/shopping-list/{item_id}", tags=["2.8 Shopping List"], summary="Supprimer un élément")
def delete_shopping_item(item_id: int, session: Session = Depends(get_session)):
    item = session.get(ShoppingItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Élément introuvable.")
    session.delete(item)
    session.commit()
    return {"message": "Élément supprimé"}


@app.post("/carpools", response_model=Carpool, tags=["3. Covoiturage (Bonus)"], summary="Proposer un covoiturage")
def create_carpool(carpool: Carpool, session: Session = Depends(get_session)):
    event = session.get(Event, carpool.event_id)
    if not event or not event.covoiturage_actif:
        raise HTTPException(status_code=400, detail="Le covoiturage n'est pas activé pour cet événement.")
    session.add(carpool)
    session.commit()
    session.refresh(carpool)
    return carpool

@app.get("/carpools", response_model=List[Carpool], tags=["3. Covoiturage (Bonus)"], summary="Lister les covoiturages d'un événement")
def read_carpools(event_id: int, session: Session = Depends(get_session)):
    return session.exec(select(Carpool).where(Carpool.event_id == event_id)).all()

@app.delete("/carpools/{carpool_id}", tags=["3. Covoiturage (Bonus)"], summary="Supprimer un covoiturage")
def delete_carpool(carpool_id: int, session: Session = Depends(get_session)):
    cp = session.get(Carpool, carpool_id)
    if not cp:
        raise HTTPException(status_code=404, detail="Covoiturage introuvable.")
    session.delete(cp)
    session.commit()
    return {"message": "Covoiturage supprimé"}