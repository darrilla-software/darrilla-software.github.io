"""Render the player PDFs from the same text and artwork as the web guides."""

import argparse
from html import escape
import json
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

SITE = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = letter
LEFT = 42
BODY = WIDTH - 2 * LEFT
INK = '#183734'
GREEN = '#174637'
TEAL = '#28625a'
CREAM = '#fffdf6'
PALE = '#e8f0e0'
MINT = '#f3f6ea'
GOLD = '#f5e8bd'
HONEY = '#795a21'
BLUE = '#e6eff4'
OCEAN = '#27586f'


class Guide:
    def __init__(self, file, name):
        self.canvas = Canvas(str(file), pagesize=letter, pageCompression=1, invariant=1)
        self.canvas.setTitle(f'BananaRilla {name}')
        self.canvas.setAuthor('Darrilla Software')
        self.name = name
        self.page = 0
        self.artwork = {}

    def box(self, x, top, width, height, color, radius=0):
        self.canvas.setFillColor(HexColor(color))
        self.canvas.roundRect(x, HEIGHT - top - height, width, height, radius, fill=1, stroke=0)

    def text(self, value, x, top, width=BODY, size=12, bold=False, color=INK):
        text = Paragraph(escape(value), ParagraphStyle(
            'guide', fontName='Helvetica-Bold' if bold else 'Helvetica', fontSize=size,
            leading=size * 1.25, textColor=HexColor(color), splitLongWords=False,
        ))
        _, height = text.wrap(width, HEIGHT)
        text.drawOn(self.canvas, x, HEIGHT - top - height)
        return top + height

    def art(self, relative, x, top, width, height):
        if relative not in self.artwork:
            with Image.open(SITE / relative.lstrip('/')) as source:
                self.artwork[relative] = ImageReader(source.convert('RGBA'))
        self.canvas.drawImage(self.artwork[relative], x, HEIGHT - top - height, width, height,
                              preserveAspectRatio=True, anchor='c', mask='auto')

    def start(self, section, title, tag='', anchor=None, color=GREEN):
        self.page += 1
        if anchor:
            self.canvas.bookmarkPage(anchor)
            self.canvas.addOutlineEntry(title, anchor)
        self.box(0, 0, WIDTH, HEIGHT, CREAM)
        self.box(0, 0, WIDTH, 108, color)
        self.text(section.upper(), LEFT, 22, size=10, bold=True, color='#ffda81')
        self.text(title, LEFT, 40, size=28, bold=True, color='#ffffff')
        self.text(tag, LEFT, 79, size=12, color='#ffffff')
        self.box(LEFT, 750, BODY, 1, '#b7c8b7')
        self.text(f'BananaRilla  •  {self.name}', LEFT, 760, size=9, color=TEAL)
        self.text(str(self.page), WIDTH - LEFT - 20, 759, width=20, size=10, bold=True, color=TEAL)

    def end(self, content_bottom):
        if content_bottom > 736:
            raise ValueError(f'{self.name}, page {self.page}: content ends at {content_bottom:.1f}')
        self.canvas.showPage()

    def block(self, title, body, y, color):
        y = self.text(title, LEFT + 14, y + 10, BODY - 28, size=12, bold=True, color=color)
        return self.text(body, LEFT + 14, y + 3, BODY - 28, size=11.5) + 10

    def list_blocks(self, entries, y, color=TEAL):
        for entry in entries:
            y = self.block(entry['name'], entry['help'], y, color)
            for index, step in enumerate(entry.get('steps', ()), 1):
                self.text(f'{index}.', LEFT + 19, y, 15, size=11.5, bold=True, color=color)
                y = self.text(step, LEFT + 36, y, BODY - 50, size=11.5) + 5
        return y

    def linked_label(self, label, x, top, width, anchor):
        bottom = self.text(label, x, top, width, size=12, bold=True, color=TEAL)
        self.canvas.linkRect('', anchor, (x, HEIGHT - bottom, x + width, HEIGHT - top),
                             relative=0, thickness=0)
        return bottom


def render_strategy(file, data):
    g = Guide(file, 'Strategy Guide')
    defenders = {item['address']: item for item in data['defenders']}
    thieves = {item['address']: item for item in data['thieves']}
    g.start('Player guide', 'BananaRilla Strategy Guide',
            'Build a team. Grow its powers. Bring the bananas home.', 'strategy')
    g.box(LEFT, 127, BODY, 268, PALE, 14)
    g.art('/assets/images/bananarilla-icon.webp', LEFT + 15, 143, 232, 232)
    g.art(defenders['defender-sun-prism']['max_art'], 278, 149, 126, 153)
    g.art(thieves['thief-capybara-caravan']['art'], 361, 191, 175, 173)
    g.text('Find the right Rilla for the job', LEFT, 423, size=22, bold=True)
    g.text('Start with Adventure, then turn to the Rillas or thieves you see on your trail. '
           'Every defender has its ten upgrades in the order you buy them.', LEFT, 462, size=14)
    for y, title, anchor in [
        (524, 'Adventure unlocks and mastery', 'adventure'),
        (550, 'Additional purchases', 'additional-purchases'),
        (576, 'Targeting and swaps', 'targeting-and-swaps'),
        (602, 'Defenders and all 200 upgrades', data['defenders'][0]['address']),
        (628, 'Appendix A  •  Team strategies', data['teams'][0]['address']),
        (654, 'Appendix B  •  Thieves and counters', data['thieves'][0]['address']),
    ]:
        g.linked_label(title, LEFT, y, 335, anchor)
    g.text('Find all 40 cards in the companion BananaRilla Challenge Guide.', LEFT, 690, size=12)
    g.end(708)

    g.start('Adventure', 'Start an Adventure',
            'Choose a map, set up your Rillas and watch the return trail.', 'adventure')
    g.end(g.list_blocks(data['adventure'][:5], 117))

    g.start('Adventure', 'Mastery and map records',
            'Open the Mastery Book from the Adventure Maps screen.', 'mastery')
    g.end(g.list_blocks(data['adventure'][5:], 117))

    g.start('Adventure and Sandbox', 'Additional purchases',
            'Buy powers with Jungle Coins before, between or during rounds.', 'additional-purchases')
    g.end(g.list_blocks(data['purchases'], 117))

    g.start('Field strategy', 'Targeting and swaps',
            'Give each part of the trail the help it needs.', 'targeting-and-swaps')
    g.end(g.list_blocks(data['field_choices'], 117))

    g.start('Field strategy', 'Air coverage and placement',
            'Give each flyer a counter and make room for your team.', 'field-tools')
    g.end(g.list_blocks(data['field_tools'], 117))

    for entry in data['defenders']:
        g.start('Defenders', entry['name'], entry['tag'], entry['address'])
        g.box(LEFT, 122, BODY, 119, PALE, 12)
        g.art(entry['art'], LEFT + 6, 128, 84, 88)
        g.art(entry['max_art'], WIDTH - LEFT - 100, 128, 94, 88)
        g.text('Starting Rilla', LEFT + 19, 222, width=80, size=9, bold=True)
        g.text('All 10 upgrades', WIDTH - LEFT - 90, 222, width=90, size=9, bold=True)
        top = g.text(entry['description'], LEFT + 100, 136, BODY - 207, size=10.8)
        top = g.text(entry['place'], LEFT + 100, top + 7, BODY - 207, size=10.8, bold=True)
        if top > 228:
            raise ValueError(f'{entry["name"]}: defender profile exceeds artwork panel')
        y = g.text('Who to team up with', LEFT, 254, size=12, bold=True, color=TEAL)
        y = g.text(entry['pair'], LEFT, y + 3, size=11)
        y = g.text('Useful against', LEFT, y + 10, size=12, bold=True, color=TEAL) + 5
        width = (BODY - 16) / 3
        row_bottom = y
        for i, counter in enumerate(entry['counters']):
            x = LEFT + i * (width + 8)
            g.box(x, y, width, 70, MINT, 8)
            g.art(thieves[counter['address']]['art'], x + 4, y + 8, 47, 48)
            bottom = g.text(counter['name'], x + 52, y + 8, width - 58, size=9, bold=True)
            bottom = g.text(counter['why'], x + 52, bottom + 2, width - 58, size=9)
            row_bottom = max(row_bottom, bottom)
        if row_bottom > y + 67:
            raise ValueError(f'{entry["name"]}: counter text exceeds its card')
        g.text('6–10  •  Unlock after 50 catches', LEFT + 328, y + 83,
               width=BODY - 328, size=9, bold=True, color=HONEY)
        y = g.text('All ten upgrades in purchase order', LEFT, y + 81, size=13, bold=True) + 5
        for i, upgrade in enumerate(entry['upgrades'], 1):
            lane = GOLD if i > 5 else PALE
            g.box(LEFT, y + 2, 21, 14, lane, 4)
            g.text(str(i), LEFT + 4, y + 3, width=17, size=8.6, bold=True)
            g.text(upgrade['name'], LEFT + 28, y + 2, width=137, size=10.8, bold=True)
            end = g.text(upgrade['help'], LEFT + 166, y + 2, width=BODY - 166, size=11)
            y = max(end + 3, y + 22)
        y = g.text(entry['note'], LEFT, y + 8, size=10, color=TEAL)
        g.end(y)

    for team in data['teams']:
        g.start('Appendix A  •  Team strategies', team['name'], team['description'], team['address'], HONEY)
        g.box(LEFT, 127, BODY, 139, GOLD, 12)
        width = BODY / len(team['members'])
        for i, address in enumerate(team['members']):
            member = defenders[address]
            x = LEFT + i * width
            g.art(member['art'], x + 8, 135, width - 16, 98)
            g.linked_label(member['name'], x + 9, 236, width - 18, address)
        g.end(g.list_blocks(team['steps'], 283, HONEY))

    for thief in data['thieves']:
        g.start('Appendix B  •  Thieves and counters', thief['name'], thief['tag'], thief['address'], OCEAN)
        g.box(LEFT, 128, BODY, 201, BLUE, 12)
        g.art(thief['art'], LEFT + 12, 137, 204, 184)
        bottom = g.text('What it does', LEFT + 231, 151, BODY - 247, size=17, bold=True, color=OCEAN)
        bottom = g.text(thief['description'], LEFT + 231, bottom + 6, BODY - 247, size=13)
        if bottom > 316:
            raise ValueError(f'{thief["name"]}: description exceeds artwork panel')
        y = g.text('Who can stop it', LEFT, 342, size=18, bold=True, color=OCEAN) + 9
        for counter in thief['counters']:
            g.box(LEFT, y, BODY, 63, BLUE, 8)
            g.art(defenders[counter['address']]['art'], LEFT + 7, y + 4, 54, 54)
            bottom = g.linked_label(counter['name'], LEFT + 71, y + 9, BODY - 84, counter['address'])
            bottom = g.text(counter['why'], LEFT + 71, bottom + 3, BODY - 84, size=11.5)
            if bottom > y + 58:
                raise ValueError(f'{thief["name"]}: counter exceeds its card')
            y += 68
        y = g.block('Try this on the map', thief['place'], y + 3, OCEAN)
        g.end(g.block('Watch out', thief['note'], y, OCEAN))
    g.canvas.save()


def render_challenges(file, data, defenders):
    g = Guide(file, 'Challenge Guide')
    rewards = {rilla['address']: rilla for rilla in defenders}
    g.start('Adventure challenges', 'BananaRilla Challenge Guide',
            'All 40 cards, with a plan to try and a prize to earn.', 'challenges', HONEY)
    g.box(LEFT, 127, BODY, 177, GOLD, 12)
    g.art(rewards['defender-ninja']['art'], LEFT + 19, 136, 143, 147)
    g.art(rewards['defender-gold']['max_art'], LEFT + 101, 145, 128, 147)
    y = g.text('Start with a familiar trail', LEFT + 240, 151, BODY - 255, size=18, bold=True)
    for group in data['groups']:
        y = g.linked_label(group['name'], LEFT + 240, y + 6, BODY - 256, group['address'])
    g.end(g.list_blocks(data['start'], 316, HONEY))

    for group in data['groups']:
        cards = group['cards']
        # Spread each group across as few pages as possible, with up to five cards per page.
        pages = (len(cards) + 4) // 5
        for index in range(pages):
            batch = cards[index * len(cards) // pages:(index + 1) * len(cards) // pages]
            g.start('Adventure challenges', group['name'],
                    f'Cards {batch[0]["number"]}–{batch[-1]["number"]}',
                    group['address'] if index == 0 else None, HONEY)
            y = 124
            for card in batch:
                reward = rewards[card['reward']]
                g.box(LEFT, y, BODY, 110, GOLD if card['number'] == 21 else MINT, 10)
                g.art(reward['art'], LEFT + 8, y + 18, 68, 67)
                x, width = LEFT + 83, BODY - 97
                bottom = g.text(f'{card["number"]}. {card["name"]}', x, y + 9, width, size=15, bold=True)
                bottom = g.text(card['rule'], x, bottom + 3, width, size=10.5, bold=True)
                bottom = g.text(card['tip'], x, bottom + 4, width, size=10.3)
                bottom = g.text('Win reward  •  ' + reward['name'], x, bottom + 4, width,
                                size=10, bold=True, color=HONEY)
                if bottom > y + 105:
                    raise ValueError(f'{card["name"]}: challenge text exceeds its card')
                y += 119
            g.end(y)
    g.canvas.save()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=SITE / 'assets/docs')
    output = parser.parse_args().output
    output.mkdir(parents=True, exist_ok=True)
    strategy = json.loads((SITE / '_data/bananarilla_guide.json').read_text())
    challenges = json.loads((SITE / '_data/bananarilla_challenges.json').read_text())
    render_strategy(output / 'bananarilla-defender-cheat-sheet.pdf', strategy)
    render_challenges(output / 'bananarilla-challenge-guide.pdf', challenges, strategy['defenders'])
