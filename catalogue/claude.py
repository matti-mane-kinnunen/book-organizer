"""Ask Claude what is on a shelf."""

import base64
import json
from dataclasses import dataclass

import anthropic
from anthropic.lib.credentials import WorkloadIdentityError
from django.conf import settings

from .models import Title

PROMPT = """These images show one bookshelf from left to right. Neighbouring images overlap, so the same physical book can appear at the edge of two images; list it once. If the shelf really holds two copies of a book, list both.
List everything to read on this shelf: books, magazines, maps and notebooks. Go through the upright ones from left to right, then any lying flat from top to bottom. Include items in flat piles, turned the wrong way or partly hidden, if you can see that they are there. One thing that can be picked up is one item, so a folder of maps is one item. Leave out other objects, such as laptops, CDs and boxes, and leave out items from other shelves that show at the edges.
Give the kind of each item: book, magazine, map or notebook.
Copy author and title as printed on the spine, in the original language and spelling, with volume or issue numbers. Do not translate. Do not guess: if you know the book only from part of the text, give what you can and set status to "partial". If no author or title can be read, set status to "unreadable" and describe the spine briefly in note. Use empty strings for what is not visible."""

FIELDS = {
    'kind': {'type': 'string', 'enum': Title.Kind.values},
    'author': {'type': 'string'},
    'title': {'type': 'string'},
    'publisher': {'type': 'string'},
    'status': {'type': 'string', 'enum': ['read', 'partial', 'unreadable']},
    'note': {'type': 'string'},
}


def _list_of(fields):
    return {'type': 'object', 'additionalProperties': False, 'required': list(fields), 'properties': fields}


SCHEMA = _list_of({'books': {'type': 'array', 'items': _list_of(FIELDS)}})


# Seconds. A shelf has taken less than one minute.
TIMEOUT = 300
SIGN_IN = (
    'You are not signed in to Claude, or the sign-in has ended. Write "ant auth login" in the '
    'terminal and sign in. Then press "Try again" here.'
)


class ReadingError(Exception):
    """The shelf was not read. The text can be shown to the user.

    An answer that cannot be used is paid for too, so its tokens are kept.
    """

    def __init__(self, text, input_tokens=0, output_tokens=0):
        super().__init__(text)
        self.input_tokens, self.output_tokens = input_tokens, output_tokens


@dataclass
class Answer:
    items: list
    model: str
    input_tokens: int
    output_tokens: int


def read_shelf(pieces):
    """Send the pieces of one shelf, from left to right, and return the list. This costs money."""
    try:
        response = _send(build_request(pieces))
    except anthropic.APITimeoutError:
        raise ReadingError(
            f'Claude did not answer in {TIMEOUT // 60} minutes. The shelf may have been charged anyway.'
        ) from None
    except anthropic.APIConnectionError:
        raise ReadingError('No connection to Claude. Check the internet connection.') from None
    except (anthropic.AuthenticationError, anthropic.CredentialsError):
        raise ReadingError(SIGN_IN) from None
    except WorkloadIdentityError as error:
        # Renewing the sign-in failed. A server error passes, anything else needs a new sign-in.
        if (error.status_code or 0) >= 500:
            raise ReadingError('The Claude sign-in did not answer. Try again in a minute.') from error
        raise ReadingError(SIGN_IN) from None
    except anthropic.RateLimitError:
        raise ReadingError('Claude is getting too many requests. Try again in a minute.') from None
    except anthropic.InternalServerError as error:
        raise ReadingError('Claude is busy or does not work right now. Try again in a minute.') from error
    except anthropic.APIStatusError as error:
        raise ReadingError(f'Claude answered with an error: {error.message}'[:500]) from error
    except (anthropic.AnthropicError, TypeError) as error:
        # The client raises these before sending. It has no own error for a missing sign-in.
        if 'authentication method' in str(error):
            raise ReadingError(SIGN_IN) from None
        raise ReadingError(f'The request could not be sent: {error}'[:500]) from error
    return parse(response)


def _send(request):
    """Send the request once. The library would repeat it, and each one may be paid for (D35)."""
    client = anthropic.Anthropic(timeout=TIMEOUT, max_retries=0)
    try:
        return client.beta.messages.create(**request)
    except anthropic.AuthenticationError:
        # An old sign-in is renewed after it has been rejected. A rejected request costs nothing.
        return client.beta.messages.create(**request)


def build_request(pieces):
    images = [
        {
            'type': 'image',
            'source': {
                'type': 'base64',
                'media_type': 'image/jpeg',
                'data': base64.standard_b64encode(piece.read_bytes()).decode(),
            },
        }
        for piece in pieces
    ]
    return {
        'model': settings.CLAUDE_MODEL,
        'max_tokens': 16000,
        'output_config': {
            'effort': settings.CLAUDE_EFFORT,
            'format': {'type': 'json_schema', 'schema': SCHEMA},
        },
        'messages': [{'role': 'user', 'content': [*images, {'type': 'text', 'text': PROMPT}]}],
        # If a safety filter stops the request by mistake, another Claude model reads the shelf.
        'betas': ['server-side-fallback-2026-07-01'],
        'fallbacks': 'default',
    }


def parse(response):
    problems = {
        'max_tokens': 'The list was too long and was cut off.',
        'refusal': 'Claude declined to read this photo.',
    }
    usage = response.usage
    tokens = usage.input_tokens, usage.output_tokens
    unusable = 'Claude did not return a usable list.'
    if response.stop_reason != 'end_turn':
        raise ReadingError(problems.get(response.stop_reason, unusable), *tokens)
    texts = [block.text for block in response.content if block.type == 'text']
    try:
        items = json.loads(texts[-1])['books']
    except (IndexError, KeyError, ValueError):
        raise ReadingError(unusable, *tokens) from None
    return Answer(items, response.model, *tokens)
