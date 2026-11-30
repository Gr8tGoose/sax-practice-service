"""Shared JSON error responses."""

from flask import jsonify


def validation_error(message):
    return jsonify({"code": "VALIDATION_ERROR", "message": message}), 400


def username_taken():
    return jsonify({"code": "USERNAME_TAKEN", "message": "That username is already in use."}), 409
