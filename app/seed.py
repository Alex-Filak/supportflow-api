from app.database import Base, SessionLocal, engine, ensure_sqlite_schema
from app.models import AgentSkill, Category, User, UserRole
from app.security import get_password_hash


DEMO_USERS = [
    ("admin@example.com", "admin123", "Admin User", UserRole.admin, None),
    ("client@example.com", "client123", "Client User", UserRole.client, None),
    ("agent1@example.com", "agent123", "Agent One", UserRole.support_agent, "123456789"),
    ("agent2@example.com", "agent123", "Agent Two", UserRole.support_agent, "123456790"),
    ("agent3@example.com", "agent123", "Agent Three", UserRole.support_agent, "123456791"),
]

CATEGORIES = [
    ("Billing", "Payment and invoice questions"),
    ("Technical Issue", "Product bugs and technical incidents"),
    ("Account Access", "Login, password, and account recovery"),
    ("Delivery", "Delivery status and shipping problems"),
]

SKILLS = {
    "agent1@example.com": {"Billing": 5, "Account Access": 5},
    "agent2@example.com": {"Technical Issue": 5},
    "agent3@example.com": {"Delivery": 5, "Billing": 4},
}


def get_or_create_user(
    db, email: str, password: str, full_name: str, role: UserRole, telegram_chat_id: str | None
) -> User:
    user = db.query(User).filter(User.email == email).first()
    if user:
        user.telegram_chat_id = telegram_chat_id
        return user
    user = User(
        email=email,
        hashed_password=get_password_hash(password),
        full_name=full_name,
        role=role,
        telegram_chat_id=telegram_chat_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_or_create_category(db, name: str, description: str) -> Category:
    category = db.query(Category).filter(Category.name == name).first()
    if category:
        return category
    category = Category(name=name, description=description)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def seed():
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    db = SessionLocal()
    try:
        users = {
            email: get_or_create_user(db, email, password, full_name, role, telegram_chat_id)
            for email, password, full_name, role, telegram_chat_id in DEMO_USERS
        }
        categories = {
            name: get_or_create_category(db, name, description) for name, description in CATEGORIES
        }
        for email, skill_map in SKILLS.items():
            agent = users[email]
            for category_name, level in skill_map.items():
                category = categories[category_name]
                existing = (
                    db.query(AgentSkill)
                    .filter(AgentSkill.agent_id == agent.id, AgentSkill.category_id == category.id)
                    .first()
                )
                if existing:
                    existing.skill_level = level
                else:
                    db.add(AgentSkill(agent_id=agent.id, category_id=category.id, skill_level=level))
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
    print("Seed data loaded.")
