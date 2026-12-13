import uuid

from django.contrib.auth.models import User
from django.db import models


class Bucket(models.Model):
    key = models.CharField(primary_key=True, max_length=64)
    window = models.IntegerField(db_index=True)
    hits = models.PositiveIntegerField(default=0)


class Record(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="records")
    reviewers = models.ManyToManyField(User, related_name="invitations")
    title = models.CharField(max_length=140)
    source = models.URLField(max_length=500, blank=True)
    rights = models.CharField(max_length=250, blank=True)
    synthetic = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
    original = models.BinaryField()
    preview = models.BinaryField(null=True)
    extension = models.CharField(max_length=4)
    digest = models.CharField(max_length=64)
    public_consent = models.BooleanField(default=False)
    training_consent = models.BooleanField(default=False)

    def __str__(self):
        return self.title


class Entry(models.Model):
    record = models.ForeignKey(Record, on_delete=models.CASCADE, related_name="entries")
    author = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)
    created = models.DateTimeField(auto_now_add=True)
    kind = models.CharField(max_length=24)
    data = models.JSONField()

    class Meta:
        ordering = ["-id"]
