import os
from datetime import date, timedelta
from typing import List

from sqlalchemy import String, and_, create_engine, func, or_, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from Crawlers.Job import Job

DB_PATH = os.environ.get("MAANG_DB", "database.db")
PER_PAGE = 25
KNOWN = ("amazon", "apple", "google", "meta", "microsoft", "netflix", "anthropic", "openai")


class Base(DeclarativeBase):
    pass


class DBjob(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(30))
    desc: Mapped[str] = mapped_column(String(300))
    date: Mapped[str] = mapped_column(String(300))
    location: Mapped[str] = mapped_column(String(300))
    url: Mapped[str] = mapped_column(String(300))
    company: Mapped[str] = mapped_column(String(30))

    def replace_company(self, company: str, jobs: List[Job]) -> int:
        """Swap one company's postings in a single transaction. Old rows stay if the crawl returned nothing."""
        rows = {j.id: j for j in jobs}  # dedupe, ids are primary keys
        if not rows:
            return 0
        with Session(engine) as session, session.begin():
            session.query(DBjob).filter(func.lower(DBjob.company) == company).delete(synchronize_session=False)
            session.add_all(DBjob(id=j.id, title=j.title, location=j.location, desc=j.desc, date=j.date,
                                  url=j.url, company=j.company) for j in rows.values())
        return len(rows)

    def _clauses(self, desc, location, company):
        clauses = []
        for word in (desc or "").split():
            clauses.append(or_(DBjob.title.ilike(f"%{word}%"), DBjob.desc.ilike(f"%{word}%")))
        if location and location.strip():
            clauses.append(DBjob.location.ilike(f"%{location.strip()}%"))
        if company and company.strip():
            clauses.append(DBjob.company.ilike(f"%{company.strip()}%"))
        return clauses

    def search_page(self, desc, location, company, page=1, per_page=PER_PAGE):
        clauses = self._clauses(desc, location, company)
        with Session(engine) as session:
            q = session.query(DBjob).filter(and_(*clauses))
            total = q.count()
            rows = q.order_by(DBjob.date.desc(), DBjob.id).offset((page - 1) * per_page).limit(per_page).all()
        return rows, total

    def latest_page(self, page=1, per_page=PER_PAGE):
        with Session(engine) as session:
            total = session.query(func.count(DBjob.id)).scalar() or 0
            rows = session.query(DBjob).order_by(DBjob.date.desc(), DBjob.id) \
                .offset((page - 1) * per_page).limit(per_page).all()
        return rows, total

    def latest(self, n=50):
        with Session(engine) as session:
            return session.query(DBjob).order_by(DBjob.date.desc(), DBjob.id).limit(n).all()

    def counts(self):
        with Session(engine) as session:
            return dict(session.query(DBjob.company, func.count()).group_by(DBjob.company).all())

    # ---------- statistics ----------
    def all_pairs(self):
        with Session(engine) as session:
            return session.execute(text("select lower(title), lower(location) from jobs")).all()

    def recency(self):
        today = date.today()
        d7 = (today - timedelta(days=7)).isoformat()
        d30 = (today - timedelta(days=30)).isoformat()
        with engine.begin() as conn:
            total = conn.execute(text("select count(*) from jobs")).scalar() or 0
            last7 = conn.execute(text("select count(*) from jobs where date >= :d"), {"d": d7}).scalar() or 0
            last30 = conn.execute(text("select count(*) from jobs where date >= :d"), {"d": d30}).scalar() or 0
        return {"total": total, "last7": last7, "last30": last30}

    def snapshot(self):
        """Record today's per-company counts so increase/decline trends accrue over time."""
        today = date.today().isoformat()
        with engine.begin() as conn:
            for comp, n in self.counts().items():
                conn.execute(text("INSERT INTO stats_daily(day, company, count) VALUES (:d,:c,:n) "
                                  "ON CONFLICT(day, company) DO UPDATE SET count=:n"),
                             {"d": today, "c": comp, "n": n})

    def trend(self, days=60):
        cutoff = (date.today() - timedelta(days=days)).isoformat()
        with engine.begin() as conn:
            rows = conn.execute(text("select day, sum(count) from stats_daily where day >= :c "
                                     "group by day order by day"), {"c": cutoff}).all()
        return [(r[0], int(r[1] or 0)) for r in rows]


engine = create_engine(f"sqlite:///{DB_PATH}")
DBjob.metadata.create_all(engine)

with engine.begin() as conn:
    conn.execute(text("CREATE TABLE IF NOT EXISTS stats_daily "
                      "(day TEXT, company TEXT, count INTEGER, PRIMARY KEY(day, company))"))
    # pre-2026 rows stored Amazon's legal entity ("ADCI - Karnataka", ...) as the company;
    # normalise case and fold any non-whitelisted company back to amazon.
    conn.execute(text("UPDATE jobs SET company=lower(company) WHERE company != lower(company)"))
    _in = ",".join(f"'{c}'" for c in KNOWN)
    conn.execute(text(f"UPDATE jobs SET company='amazon' WHERE lower(company) NOT IN ({_in})"))
