using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// Shared pieces for the procedural cloud animations: easing curves, and
    /// small sprites drawn once at runtime so the effects need no extra art.
    /// </summary>
    public static class CloudFx
    {
        private static Sprite softDot;
        private static Sprite streak;
        private static Sprite cloudPuff;

        // a lump of cloud in the art's own style: # sunlit, + crease, - shaded underside
        private static readonly string[] PuffPixels =
        {
            "....###.....",
            "..#######...",
            ".#########..",
            ".####+####+.",
            "###########+",
            "##+#######++",
            "#+++###+++--",
            "-+--++-----.",
            ".----------.",
            "...------..."
        };
        private static Sprite placeholderCloud;

        /// <summary>
        /// A plain puffy cloud shape, one unit wide and half a unit tall. Stands
        /// in for any cloud type that has no artwork assigned yet; the cloud
        /// tints and stretches it to suit the type.
        /// </summary>
        public static Sprite PlaceholderCloud
        {
            get
            {
                if (placeholderCloud == null)
                {
                    placeholderCloud = MakePlaceholderCloud(128, 64);
                }

                return placeholderCloud;
            }
        }

        /// <summary>A soft round blob one world unit across. Puffs, glows, splashes.</summary>
        public static Sprite SoftDot
        {
            get
            {
                if (softDot == null)
                {
                    softDot = MakeSoftDot(64);
                }

                return softDot;
            }
        }

        /// <summary>A small lump of cloud one world unit wide, in hard pixels to match the cloud art.</summary>
        public static Sprite CloudPuff
        {
            get
            {
                if (cloudPuff == null)
                {
                    cloudPuff = MakeCloudPuff();
                }

                return cloudPuff;
            }
        }

        /// <summary>
        /// A soft vertical line one world unit long, brightest at the bottom.
        /// Raindrops and the updraft sparkle off a cirrus.
        /// </summary>
        public static Sprite Streak
        {
            get
            {
                if (streak == null)
                {
                    streak = MakeStreak(8, 64);
                }

                return streak;
            }
        }

        // ------------------------------------------------------------------
        // Easing. t runs 0 to 1; the result is 0 at the start and 1 at the end.
        // ------------------------------------------------------------------

        /// <summary>Fast start, gentle stop.</summary>
        public static float OutCubic(float t)
        {
            t = Mathf.Clamp01(t);
            float u = 1f - t;
            return 1f - u * u * u;
        }

        /// <summary>Overshoots a little past 1 before settling: a puff popping into shape.</summary>
        public static float OutBack(float t)
        {
            t = Mathf.Clamp01(t);
            const float c1 = 1.70158f;
            const float c3 = c1 + 1f;
            float u = t - 1f;
            return 1f + c3 * u * u * u + c1 * u * u;
        }

        /// <summary>Slow start and stop. Used for the storm cloud's climb.</summary>
        public static float InOutSine(float t)
        {
            t = Mathf.Clamp01(t);
            return -(Mathf.Cos(Mathf.PI * t) - 1f) * 0.5f;
        }

        // ------------------------------------------------------------------
        // Sprites
        // ------------------------------------------------------------------

        private static Sprite MakeSoftDot(int size)
        {
            Texture2D texture = NewTexture(size, size, "CloudFx Soft Dot");
            Color32[] pixels = new Color32[size * size];
            float radius = (size - 1) * 0.5f;

            for (int y = 0; y < size; y++)
            {
                for (int x = 0; x < size; x++)
                {
                    float dx = (x - radius) / radius;
                    float dy = (y - radius) / radius;
                    float a = Mathf.Clamp01(1f - Mathf.Sqrt(dx * dx + dy * dy));
                    a = a * a * (3f - 2f * a);
                    pixels[y * size + x] = new Color32(255, 255, 255, (byte)(a * 255f));
                }
            }

            texture.SetPixels32(pixels);
            texture.Apply(false, true);

            Sprite sprite = Sprite.Create(texture, new Rect(0, 0, size, size), new Vector2(0.5f, 0.5f), size);
            sprite.name = texture.name;
            return sprite;
        }

        private static Sprite MakeCloudPuff()
        {
            int height = PuffPixels.Length;
            int width = PuffPixels[0].Length;
            Texture2D texture = NewTexture(width, height, "CloudFx Cloud Puff");
            texture.filterMode = FilterMode.Point;
            Color32[] pixels = new Color32[width * height];

            for (int y = 0; y < height; y++)
            {
                for (int x = 0; x < width; x++)
                {
                    Color32 colour;
                    switch (PuffPixels[height - 1 - y][x])
                    {
                        case '#': colour = new Color32(255, 255, 255, 255); break;
                        case '+': colour = new Color32(236, 241, 246, 255); break;
                        case '-': colour = new Color32(209, 227, 243, 255); break;
                        default:  colour = new Color32(255, 255, 255, 0); break;
                    }

                    pixels[y * width + x] = colour;
                }
            }

            texture.SetPixels32(pixels);
            texture.Apply(false, true);

            Sprite sprite = Sprite.Create(texture, new Rect(0, 0, width, height), new Vector2(0.5f, 0.5f), width);
            sprite.name = texture.name;
            return sprite;
        }

        private static Sprite MakeStreak(int width, int height)
        {
            Texture2D texture = NewTexture(width, height, "CloudFx Streak");
            Color32[] pixels = new Color32[width * height];
            float half = (width - 1) * 0.5f;

            for (int y = 0; y < height; y++)
            {
                // brightest at the leading (bottom) end, fading out up the tail
                float along = 1f - (float)y / (height - 1);
                for (int x = 0; x < width; x++)
                {
                    float across = 1f - Mathf.Abs(x - half) / half;
                    float a = Mathf.Clamp01(across * 1.4f) * along;
                    pixels[y * width + x] = new Color32(255, 255, 255, (byte)(a * 255f));
                }
            }

            texture.SetPixels32(pixels);
            texture.Apply(false, true);

            Sprite sprite = Sprite.Create(texture, new Rect(0, 0, width, height), new Vector2(0.5f, 0.5f), height);
            sprite.name = texture.name;
            return sprite;
        }

        private static Sprite MakePlaceholderCloud(int width, int height)
        {
            Texture2D texture = NewTexture(width, height, "CloudFx Placeholder Cloud");
            Color32[] pixels = new Color32[width * height];

            // Four overlapping puffs over a flat base, measured in pixels
            Vector3[] puffs =
            {
                new Vector3(0.27f * width, 0.40f * height, 0.21f * width),
                new Vector3(0.47f * width, 0.56f * height, 0.25f * width),
                new Vector3(0.68f * width, 0.47f * height, 0.21f * width),
                new Vector3(0.83f * width, 0.34f * height, 0.13f * width)
            };
            float baseLeft = 0.10f * width;
            float baseRight = 0.90f * width;
            float baseBottom = 0.10f * height;
            float baseTop = 0.36f * height;
            const float soft = 2.5f;

            for (int y = 0; y < height; y++)
            {
                for (int x = 0; x < width; x++)
                {
                    // Distance outside the shape, negative inside it
                    float outside = float.MaxValue;
                    for (int i = 0; i < puffs.Length; i++)
                    {
                        float dx = x - puffs[i].x;
                        float dy = y - puffs[i].y;
                        outside = Mathf.Min(outside, Mathf.Sqrt(dx * dx + dy * dy) - puffs[i].z);
                    }

                    float bx = Mathf.Max(baseLeft - x, x - baseRight);
                    float by = Mathf.Max(baseBottom - y, y - baseTop);
                    outside = Mathf.Min(outside, Mathf.Max(bx, by));

                    float a = Mathf.Clamp01(0.5f - outside / soft);

                    // Lighter on top, a little shade underneath
                    float shade = Mathf.Lerp(0.82f, 1f, (float)y / (height - 1));
                    byte grey = (byte)(shade * 255f);
                    pixels[y * width + x] = new Color32(grey, grey, (byte)Mathf.Min(255f, grey + 8f), (byte)(a * 255f));
                }
            }

            texture.SetPixels32(pixels);
            texture.Apply(false, true);

            Sprite sprite = Sprite.Create(texture, new Rect(0, 0, width, height), new Vector2(0.5f, 0.5f), width);
            sprite.name = texture.name;
            return sprite;
        }

        private static Texture2D NewTexture(int width, int height, string name)
        {
            Texture2D texture = new Texture2D(width, height, TextureFormat.RGBA32, false);
            texture.name = name;
            texture.wrapMode = TextureWrapMode.Clamp;
            texture.filterMode = FilterMode.Bilinear;
            return texture;
        }
    }
}
