from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import SessionLocal, engine, Base
from app.models import Event

app = FastAPI()

templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

Base.metadata.create_all(bind=engine)


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    db: Session = SessionLocal()

    featured_events = db.query(Event).order_by(Event.id.desc()).limit(3).all()
    total_events = db.query(Event).count()
    total_categories = db.query(Event.category).distinct().count()

    places = [
        {
            "name": "Bandırma Vapuru Müzesi",
            "type": "Müze",
            "location": "İlkadım, Samsun",
            "description": "Milli Mücadele ruhunu yansıtan, Samsun’un en önemli simgesel noktalarından biridir."
        },
        {
            "name": "Samsun Kent Müzesi",
            "type": "Müze",
            "location": "İlkadım, Samsun",
            "description": "Şehrin tarihini, kültürel gelişimini ve sosyal yaşamını anlatan önemli bir müzedir."
        },
        {
            "name": "Atakum Sanat Merkezi",
            "type": "Sanat Merkezi",
            "location": "Atakum, Samsun",
            "description": "Konser, tiyatro ve çeşitli kültür-sanat etkinliklerine ev sahipliği yapan bir merkezdir."
        },
        {
            "name": "Amisos Tepesi",
            "type": "Tarihi Nokta",
            "location": "İlkadım, Samsun",
            "description": "Tarihi dokusu ve manzarasıyla kültürel gezi rotalarında öne çıkan önemli bir duraktır."
        }
    ]

    stats = {
        "total_events": total_events,
        "total_places": len(places),
        "total_categories": total_categories
    }

    db.close()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "featured_events": featured_events,
            "stats": stats
        }
    )


@app.get("/events", response_class=HTMLResponse)
def events_page(
    request: Request,
    category: str = "Tümü",
    search: str = "",
    sort: str = "newest"
):
    db: Session = SessionLocal()

    categories = ["Tümü", "Konser", "Tiyatro", "Sergi", "Atölye"]
    query = db.query(Event)

    if category != "Tümü":
        query = query.filter(Event.category == category)

    if search.strip():
        search_term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Event.title.ilike(search_term),
                Event.venue.ilike(search_term),
                Event.description.ilike(search_term)
            )
        )

    if sort == "oldest":
        query = query.order_by(Event.id.asc())
    elif sort == "title_asc":
        query = query.order_by(Event.title.asc())
    elif sort == "title_desc":
        query = query.order_by(Event.title.desc())
    else:
        query = query.order_by(Event.id.desc())

    events = query.all()
    db.close()

    return templates.TemplateResponse(
        request=request,
        name="events.html",
        context={
            "events": events,
            "categories": categories,
            "selected_category": category,
            "search": search,
            "sort": sort
        }
    )


@app.get("/events/{event_id}", response_class=HTMLResponse)
def event_detail(request: Request, event_id: int):
    db: Session = SessionLocal()
    event = db.query(Event).filter(Event.id == event_id).first()
    db.close()

    if not event:
        return HTMLResponse(content="<h1>Etkinlik bulunamadı</h1>", status_code=404)

    return templates.TemplateResponse(
        request=request,
        name="event_detail.html",
        context={"event": event}
    )


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    db: Session = SessionLocal()
    categories = ["Konser", "Tiyatro", "Sergi", "Atölye"]
    admin_events = db.query(Event).order_by(Event.id.desc()).all()
    db.close()

    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "categories": categories,
            "admin_events": admin_events
        }
    )


@app.post("/admin")
def add_event(
    title: str = Form(...),
    category: str = Form(...),
    date: str = Form(...),
    venue: str = Form(...),
    description: str = Form(...)
):
    db: Session = SessionLocal()

    new_event = Event(
        title=title,
        category=category,
        date=date,
        venue=venue,
        description=description
    )

    db.add(new_event)
    db.commit()
    db.close()

    return RedirectResponse(url="/admin", status_code=303)


@app.get("/admin/edit/{event_id}", response_class=HTMLResponse)
def edit_event_page(request: Request, event_id: int):
    db: Session = SessionLocal()
    categories = ["Konser", "Tiyatro", "Sergi", "Atölye"]
    event = db.query(Event).filter(Event.id == event_id).first()
    db.close()

    if not event:
        return HTMLResponse(content="<h1>Etkinlik bulunamadı</h1>", status_code=404)

    return templates.TemplateResponse(
        request=request,
        name="edit_event.html",
        context={
            "event": event,
            "categories": categories
        }
    )


@app.post("/admin/edit/{event_id}")
def update_event(
    event_id: int,
    title: str = Form(...),
    category: str = Form(...),
    date: str = Form(...),
    venue: str = Form(...),
    description: str = Form(...)
):
    db: Session = SessionLocal()
    event = db.query(Event).filter(Event.id == event_id).first()

    if not event:
        db.close()
        return HTMLResponse(content="<h1>Etkinlik bulunamadı</h1>", status_code=404)

    event.title = title
    event.category = category
    event.date = date
    event.venue = venue
    event.description = description

    db.commit()
    db.close()

    return RedirectResponse(url="/admin", status_code=303)


@app.post("/admin/delete/{event_id}")
def delete_event(event_id: int):
    db: Session = SessionLocal()
    event = db.query(Event).filter(Event.id == event_id).first()

    if event:
        db.delete(event)
        db.commit()

    db.close()

    return RedirectResponse(url="/admin", status_code=303)


@app.get("/places", response_class=HTMLResponse)
def places_page(request: Request):
    places = [
        {
            "name": "Bandırma Vapuru Müzesi",
            "type": "Müze",
            "location": "İlkadım, Samsun",
            "description": "Milli Mücadele ruhunu yansıtan, Samsun’un en önemli simgesel noktalarından biridir."
        },
        {
            "name": "Samsun Kent Müzesi",
            "type": "Müze",
            "location": "İlkadım, Samsun",
            "description": "Şehrin tarihini, kültürel gelişimini ve sosyal yaşamını anlatan önemli bir müzedir."
        },
        {
            "name": "Atakum Sanat Merkezi",
            "type": "Sanat Merkezi",
            "location": "Atakum, Samsun",
            "description": "Konser, tiyatro ve çeşitli kültür-sanat etkinliklerine ev sahipliği yapan bir merkezdir."
        },
        {
            "name": "Amisos Tepesi",
            "type": "Tarihi Nokta",
            "location": "İlkadım, Samsun",
            "description": "Tarihi dokusu ve manzarasıyla kültürel gezi rotalarında öne çıkan önemli bir duraktır."
        }
    ]

    return templates.TemplateResponse(
        request=request,
        name="places.html",
        context={"places": places}
    )