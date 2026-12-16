import heapq
from datetime import date, datetime, timezone

class LetterQueue:

    def __init__(self, db):
        self.db = db
        self.queue = []

        # Load all unopened letters from the database
        letters = db.execute(
            'SELECT id, receive_date, created_at '
            'FROM letters WHERE opened_at IS NULL'
        ).fetchall()

        for letter in letters:
            heapq.heappush(
                self.queue,
                (
                    letter['receive_date'],
                    letter['created_at'],
                    letter['id']
                )
            )

    def enqueue(self, form_data):
        # Insert the new letter into the database
        created_at = datetime.now(timezone.utc).isoformat(timespec='seconds')

        cursor = self.db.execute(
            'INSERT INTO letters '
            '(title, receive_date, content, created_at, image) '
            'VALUES (?, ?, ?, ?, ?)',
            (
                form_data['title'],
                form_data['receive_date'],
                form_data['content'],
                created_at,
                form_data['image']
            )
        )

        self.db.commit()

        letter_id = cursor.lastrowid

        # Add the letter to the priority queue
        heapq.heappush(
            self.queue,
            (
                form_data['receive_date'],
                created_at,
                letter_id
            )
        )

        return letter_id

    def peek(self):
        # Check the next letter without removing it
        while self.queue:
            receive_date, created_at, letter_id = self.queue[0]

            # Check if the earliest letter is eligible
            if receive_date > datetime.now().strftime('%Y-%m-%dT%H:%M'):
                return None

            letter = self.db.execute(
                'SELECT * FROM letters '
                'WHERE id = ? AND opened_at IS NULL',
                (letter_id,)
            ).fetchone()

            if letter is None:
                heapq.heappop(self.queue)
                continue

            return letter

        return None

    def dequeue(self, letter_id):
        # Get the current date and time
        now = datetime.now().strftime('%Y-%m-%dT%H:%M')
        opened_at = datetime.now(timezone.utc).isoformat(timespec='seconds')

        # Atomically mark the letter as opened
        cursor = self.db.execute(
            'UPDATE letters SET opened_at = ? '
            'WHERE id = ? '
            'AND opened_at IS NULL '
            'AND receive_date <= ?',
            (opened_at, letter_id, now)
        )

        # Check whether exactly one letter was updated
        if cursor.rowcount != 1:
            self.db.rollback()
            return None

        self.db.commit()

        # Retrieve the updated letter
        letter = self.db.execute(
            'SELECT * FROM letters WHERE id = ?',
            (letter_id,)
        ).fetchone()

        # Remove the letter from the priority queue
        self.queue = [
            item for item in self.queue if item[2] != letter_id
        ]
        heapq.heapify(self.queue)

        return letter