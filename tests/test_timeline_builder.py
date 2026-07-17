#!/usr/bin/env python3
"""
Regression tests for TimelineBuilder._get_update_activities.

Covers a bug where the "updates" queries built their own raw SQL
with MySQL-style %s placeholders and called cursor.execute()
directly instead of routing through KanbanDB._sql(), which
translates %s into the active backend's native placeholder
('?' for SQLite). On SQLite this raised:

    sqlite3.OperationalError: near "%": syntax error

Uses the parametrized `db`/`project_id` fixtures from conftest.py,
so this runs against SQLite (always) and MySQL (when available).
"""


class TestUpdateActivitiesTimeline:
    def test_project_timeline_with_update_no_crash(self, db, project_id):
        """get_timeline_data(project_id=...) must not raise even
        when an update exists for the project."""
        db.add_update(project_id, "Kicked off investigation")

        result = db.get_timeline_data(project_id=project_id, limit=10)

        assert result['success'] is True
        contents = [
            e['details']['content'] for e in result['entries']
            if e['activity_type'] == 'update']
        assert any(
            "Kicked off investigation" in c for c in contents)

    def test_item_timeline_with_linked_update_no_crash(
            self, db, project_id):
        """get_timeline_data(item_id=...) must not raise when the
        update is linked to a specific item (JOIN update_items)."""
        item_id = db.create_item(
            project_id, 'issue', 'Bug', 'desc', 3)
        db.add_update(
            project_id, "Linked update", item_ids=[item_id])

        result = db.get_timeline_data(item_id=item_id, limit=10)

        assert result['success'] is True
        contents = [
            e['details']['content'] for e in result['entries']
            if e['activity_type'] == 'update']
        assert any("Linked update" in c for c in contents)

    def test_project_timeline_respects_limit(self, db, project_id):
        """The LIMIT %s placeholder must also translate correctly."""
        for i in range(5):
            db.add_update(project_id, f"Update {i}")

        result = db.get_timeline_data(project_id=project_id, limit=2)

        assert result['success'] is True
        update_entries = [
            e for e in result['entries']
            if e['activity_type'] == 'update']
        assert len(update_entries) <= 2
