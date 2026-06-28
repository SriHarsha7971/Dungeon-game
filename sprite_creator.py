import pygame
from PIL import Image

# -----------------------------
# SETTINGS
# -----------------------------
INPUT_IMAGE = "wp.png"      # your photo
OUTPUT_IMAGE = "uppx.png"        # saved sprite
PIXEL_SIZE = 3         # bigger = more pixelated
COLOR_LEVELS = 32                  # color reduction

# -----------------------------
# LOAD IMAGE
# -----------------------------
img = Image.open(INPUT_IMAGE).convert("RGB")

width, height = img.size

# reduce resolution
img_small = img.resize(
    (width // PIXEL_SIZE, height // PIXEL_SIZE),
    resample=Image.NEAREST
)

# reduce colors (makes pixel art look better)
img_small = img_small.quantize(colors=COLOR_LEVELS).convert("RGB")

# scale back to display size
img_pixel = img_small.resize(
    (width, height),
    resample=Image.NEAREST
)

# save sprite
img_pixel.save(OUTPUT_IMAGE)

print("✅ Sprite saved as:", OUTPUT_IMAGE)

# -----------------------------
# PREVIEW WITH PYGAME
# -----------------------------
pygame.init()

screen = pygame.display.set_mode((width, height))
pygame.display.set_caption("Pixel Art Preview")

sprite = pygame.image.load(OUTPUT_IMAGE)

running = True

while running:

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill((0,0,0))
    screen.blit(sprite, (0,0))

    pygame.display.flip()

pygame.quit()