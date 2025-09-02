import pygame
import sys
import math

# Initialize Pygame
pygame.init()

# ---------------------------- Constants ----------------------------
WIDTH, HEIGHT = 800, 600
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (200, 0, 0)
BLUE = (0, 0, 200)
GREEN = (0, 200, 0)
GREY = (200, 200, 200)

# Pen properties
PEN_WIDTH, PEN_HEIGHT = 10, 50
PEN_MASS = 1
MAX_VELOCITY = 15
FRICTION = 0.98

# Game rules
INITIAL_SHOT_PROTECTION = True  # Prevent knocking out on first shot
SHOT_COUNT = {1: 0, 2: 0}        # Track number of shots per player

# Initialize Screen
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pen Fight")
clock = pygame.time.Clock()

# Font for displaying text
font = pygame.font.SysFont(None, 36)

# ---------------------------- Pen Class ----------------------------
class Pen:
    def __init__(self, x, y, color, player):
        self.x = x
        self.y = y
        self.color = color
        self.player = player
        self.width = PEN_WIDTH
        self.height = PEN_HEIGHT
        self.vel_x = 0
        self.vel_y = 0
        self.angle = 0
        self.angular_velocity = 0

    def draw(self, surface):
        rotated_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        pygame.draw.rect(rotated_surface, self.color, (0, 0, self.width, self.height))
        rotated_surface = pygame.transform.rotate(rotated_surface, self.angle)
        rect = rotated_surface.get_rect(center=(self.x, self.y))
        surface.blit(rotated_surface, rect.topleft)

    def update(self):
        self.x += self.vel_x
        self.y += self.vel_y
        self.angle += self.angular_velocity

        # Apply friction
        self.vel_x *= FRICTION
        self.vel_y *= FRICTION
        self.angular_velocity *= FRICTION

        if abs(self.vel_x) < 0.1:
            self.vel_x = 0
        if abs(self.vel_y) < 0.1:
            self.vel_y = 0

    def flick(self, force_x, force_y):
        self.vel_x += force_x
        self.vel_y += force_y
        self.angular_velocity += (force_x - force_y) * 0.1

        speed = math.hypot(self.vel_x, self.vel_y)
        if speed > MAX_VELOCITY:
            scale = MAX_VELOCITY / speed
            self.vel_x *= scale
            self.vel_y *= scale

    def get_corners(self):
        """Returns the four corners of the rotated rectangle."""
        corners = []
        for dx, dy in [(-self.width // 2, -self.height // 2), (self.width // 2, -self.height // 2),
                       (self.width // 2, self.height // 2), (-self.width // 2, self.height // 2)]:
            angle_rad = math.radians(self.angle)
            rotated_x = dx * math.cos(angle_rad) - dy * math.sin(angle_rad)
            rotated_y = dx * math.sin(angle_rad) + dy * math.cos(angle_rad)
            corners.append((self.x + rotated_x, self.y + rotated_y))
        return corners

    def get_out_of_bounds_percentage(self):
        corners = self.get_corners()
        out_count = sum(1 for x, y in corners if x < 0 or x > WIDTH or y < 0 or y > HEIGHT)
        return (out_count / len(corners)) * 100

# ---------------------------- Collision Detection ----------------------------
def handle_collision(pen1, pen2):
    def check_collision(pen1, pen2):
        """Check if the bounding boxes of two pens are intersecting."""
        corners1 = pen1.get_corners()
        corners2 = pen2.get_corners()
        return polygons_overlap(corners1, corners2)

    def polygons_overlap(polygon1, polygon2):
        """Check if two polygons overlap using the Separating Axis Theorem (SAT)."""
        polygons = [polygon1, polygon2]
        for polygon in polygons:
            for i in range(len(polygon)):
                p1 = polygon[i]
                p2 = polygon[(i + 1) % len(polygon)]
                axis = (-(p2[1] - p1[1]), p2[0] - p1[0])
                projection1 = project_polygon(axis, polygon1)
                projection2 = project_polygon(axis, polygon2)
                if not overlap(projection1, projection2):
                    return False
        return True

    def project_polygon(axis, polygon):
        """Project a polygon onto an axis and return the min and max projections."""
        dots = [dot(axis, corner) for corner in polygon]
        return min(dots), max(dots)

    def overlap(projection1, projection2):
        """Check if two projections on an axis overlap."""
        return projection1[1] >= projection2[0] and projection2[1] >= projection1[0]

    def dot(v1, v2):
        """Dot product of two vectors."""
        return v1[0] * v2[0] + v1[1] * v2[1]

    if check_collision(pen1, pen2):
        resolve_collision(pen1, pen2)

def resolve_collision(pen1, pen2):
    dx = pen1.x - pen2.x
    dy = pen1.y - pen2.y
    distance = math.hypot(dx, dy)

    if distance == 0:
        return

    nx = dx / distance
    ny = dy / distance

    dvx = pen1.vel_x - pen2.vel_x
    dvy = pen1.vel_y - pen2.vel_y
    rel_vel = dvx * nx + dvy * ny

    if rel_vel > 0:
        return

    impulse = -(1 + 1) * rel_vel / (1 / PEN_MASS + 1 / PEN_MASS)

    impulse_x = impulse * nx
    impulse_y = impulse * ny
    pen1.vel_x += impulse_x / PEN_MASS
    pen1.vel_y += impulse_y / PEN_MASS
    pen2.vel_x -= impulse_x / PEN_MASS
    pen2.vel_y -= impulse_y / PEN_MASS

# ---------------------------- Game Initialization ----------------------------
pen1 = Pen(200, HEIGHT // 2, RED, 1)
pen2 = Pen(600, HEIGHT // 2, BLUE, 2)

running = True
current_player = 1
flicking = False
flick_start_pos = (0, 0)
winner = None
show_game_over = False

# ---------------------------- Main Game Loop ----------------------------
while running:
    clock.tick(FPS)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN and not flicking and winner is None:
            mouse_x, mouse_y = event.pos
            active_pen = pen1 if current_player == 1 else pen2
            if math.hypot(mouse_x - active_pen.x, mouse_y - active_pen.y) <= PEN_HEIGHT:
                flicking = True
                flick_start_pos = event.pos

        if event.type == pygame.MOUSEBUTTONUP and flicking and winner is None:
            flick_end_pos = event.pos
            flicking = False
            force_x = (flick_start_pos[0] - flick_end_pos[0]) / 10
            force_y = (flick_start_pos[1] - flick_end_pos[1]) / 10
            active_pen = pen1 if current_player == 1 else pen2
            if INITIAL_SHOT_PROTECTION and SHOT_COUNT[current_player] == 0:
                force_x /= 2
                force_y /= 2
            active_pen.flick(force_x, force_y)
            SHOT_COUNT[current_player] += 1
            current_player = 2 if current_player == 1 else 1

    if not show_game_over:
        pen1.update()
        pen2.update()
        handle_collision(pen1, pen2)

        pen1_out = pen1.get_out_of_bounds_percentage()
        pen2_out = pen2.get_out_of_bounds_percentage()

        if pen1_out > 50:
            winner = 2
            show_game_over = True
        elif pen2_out > 50:
            winner = 1
            show_game_over = True

    screen.fill(GREY)
    pygame.draw.rect(screen, BLACK, (0, 0, WIDTH, HEIGHT), 5)

    if not show_game_over:
        pen1.draw(screen)
        pen2.draw(screen)

        if flicking:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            pygame.draw.line(screen, GREEN, flick_start_pos, (mouse_x, mouse_y), 2)

        if winner is None:
            player_text = font.render(f"Player {current_player}'s Turn", True, BLACK)
            screen.blit(player_text, (WIDTH // 2 - player_text.get_width() // 2, 20))
    else:
        game_over_text = font.render("Game Over!", True, BLACK)
        winner_text = font.render(f"Player {winner} Wins!", True, BLACK)
        screen.blit(game_over_text, (WIDTH // 2 - game_over_text.get_width() // 2, HEIGHT // 2 - 40))
        screen.blit(winner_text, (WIDTH // 2 - winner_text.get_width() // 2, HEIGHT // 2 + 10))

    pygame.display.flip()

pygame.quit()
sys.exit()
