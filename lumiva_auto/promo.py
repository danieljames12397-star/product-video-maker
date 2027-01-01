import json, os, datetime
_P = json.load(open(os.path.join(os.path.dirname(__file__), 'promo.json')))


OFF = False  # build.py sets this for posts with "no_promo": true


def active():
    return not OFF and datetime.date.today().isoformat() < _P['until']


def caption():
    return _P['caption'] if active() else ''


def card():
    return _P['card'] if active() else ''
