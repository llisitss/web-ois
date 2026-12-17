"""trigger notify on events and registrations

Revision ID: 3f1a0c6b8d4e
Revises: 7222c5e25ea9
Create Date: 2026-12-13 13:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '3f1a0c6b8d4e'
down_revision: Union[str, Sequence[str], None] = '7222c5e25ea9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

FUNCTION = """
CREATE OR REPLACE FUNCTION notify_live() RETURNS trigger
LANGUAGE plpgsql
AS $fn$
DECLARE
    event_id bigint;
    message jsonb;
BEGIN
    IF TG_TABLE_NAME = 'registrations' THEN
        event_id := NEW.event_id;
    ELSE
        event_id := NEW.id;
    END IF;

    SELECT jsonb_build_object(
        'event_id', e.id,
        'free_seats', e.capacity - (
            SELECT count(*) FROM registrations r
            WHERE r.event_id = e.id AND r.status = 'active'
        ),
        'status', e.status
    )
    INTO message
    FROM events e
    WHERE e.id = event_id;

    PERFORM pg_notify('seats', message::text);
    RETURN NEW;
END;
$fn$
"""


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(FUNCTION)
    op.execute(
        "CREATE TRIGGER events_notify AFTER UPDATE ON events FOR EACH ROW "
        "WHEN (NEW.capacity IS DISTINCT FROM OLD.capacity OR NEW.status IS DISTINCT FROM OLD.status) "
        "EXECUTE FUNCTION notify_live()"
    )
    op.execute(
        "CREATE TRIGGER registrations_notify AFTER INSERT OR UPDATE ON registrations "
        "FOR EACH ROW EXECUTE FUNCTION notify_live()"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP TRIGGER IF EXISTS events_notify ON events")
    op.execute("DROP TRIGGER IF EXISTS registrations_notify ON registrations")
    op.execute("DROP FUNCTION IF EXISTS notify_live()")