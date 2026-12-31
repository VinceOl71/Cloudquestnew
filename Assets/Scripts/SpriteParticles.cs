using System.Collections.Generic;
using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// A small pooled particle effect made of sprites: cloud puffs, raindrops,
    /// splashes, rock dust. Particles live in world space, so a moving or
    /// vanishing owner does not drag them along or cut them off.
    ///
    /// Plain SpriteRenderers rather than a ParticleSystem, so every effect
    /// uses the same 2D material and sorting as the art it belongs to.
    /// </summary>
    public class SpriteParticles : MonoBehaviour
    {
        private class Particle
        {
            public Transform Transform;
            public SpriteRenderer Renderer;
            public Vector2 Position;
            public Vector2 Velocity;
            public Vector2 Shape;
            public Color Colour;
            public float Gravity;
            public float Age;
            public float Life;
            public float StartSize;
            public float EndSize;
            public float FloorY;
            public bool Splash;
            public bool AlignToVelocity;
            public bool Steady;
        }

        private readonly List<Particle> live = new List<Particle>();
        private readonly Stack<Particle> spare = new Stack<Particle>();

        private Material material;
        private int sortingLayerId;
        private int sortingOrder;
        private bool destroyWhenEmpty;

        /// <summary>Particles currently on screen.</summary>
        public int Count { get { return live.Count; } }

        /// <summary>
        /// Makes an emitter under <paramref name="parent"/> that draws like
        /// <paramref name="like"/>, shifted in sorting order by
        /// <paramref name="orderOffset"/> (negative puts it behind).
        /// </summary>
        public static SpriteParticles Create(string name, Transform parent, Renderer like, int orderOffset)
        {
            GameObject host = new GameObject(name);
            host.transform.SetParent(parent, false);

            SpriteParticles particles = host.AddComponent<SpriteParticles>();
            if (like != null)
            {
                particles.material = like.sharedMaterial;
                particles.sortingLayerId = like.sortingLayerID;
                particles.sortingOrder = like.sortingOrder + orderOffset;
            }

            return particles;
        }

        /// <summary>Changes the material used by particles made from now on.</summary>
        public void UseMaterial(Material newMaterial)
        {
            material = newMaterial;
        }

        /// <summary>A round puff that grows or shrinks and fades out.</summary>
        public void Puff(Vector2 position, Vector2 velocity, float life, float startSize, float endSize, Color colour)
        {
            Emit(CloudFx.SoftDot, position, velocity, life, startSize, endSize, colour, Vector2.one, 0f,
                 float.NegativeInfinity, false, false);
        }

        /// <summary>A little lump of cloud, drawn in the same hard pixels as the cloud art, that drifts and fades.</summary>
        public void CloudPuff(Vector2 position, Vector2 velocity, float life, float startSize, float endSize, Color colour)
        {
            Emit(CloudFx.CloudPuff, position, velocity, life, startSize, endSize, colour, Vector2.one, 0f,
                 float.NegativeInfinity, false, false);
        }

        /// <summary>A falling drop that stops, and optionally splashes, at <paramref name="floorY"/>.</summary>
        public void Drop(Vector2 position, Vector2 velocity, float width, float length, Color colour,
                         float floorY, bool splash)
        {
            // full strength the whole way down; it ends where it lands
            Emit(CloudFx.Streak, position, velocity, 4f, 1f, 1f, colour, new Vector2(width, length), 0f,
                 floorY, splash, true, true);
        }

        /// <summary>A streak flying along its velocity, such as an updraft sparkle.</summary>
        public void Spark(Vector2 position, Vector2 velocity, float life, float width, float length, Color colour)
        {
            Emit(CloudFx.Streak, position, velocity, life, 1f, 0.4f, colour, new Vector2(width, length), 0f,
                 float.NegativeInfinity, false, true);
        }

        /// <summary>A bit of dust or mud that falls under gravity.</summary>
        public void Debris(Vector2 position, Vector2 velocity, float life, float size, Color colour, float gravity)
        {
            Emit(CloudFx.SoftDot, position, velocity, life, size, size * 0.6f, colour, Vector2.one, gravity,
                 float.NegativeInfinity, false, false);
        }

        /// <summary>
        /// Lets the effect outlive its owner: it is unparented, finishes the
        /// particles already in the air, then removes itself.
        /// </summary>
        public void ReleaseWhenDone()
        {
            transform.SetParent(null, true);
            destroyWhenEmpty = true;
        }

        private void Emit(Sprite sprite, Vector2 position, Vector2 velocity, float life, float startSize,
                          float endSize, Color colour, Vector2 shape, float gravity, float floorY,
                          bool splash, bool alignToVelocity, bool steady = false)
        {
            if (life <= 0f)
            {
                return;
            }

            Particle p = spare.Count > 0 ? spare.Pop() : MakeParticle();
            p.Renderer.sprite = sprite;
            if (material != null)
            {
                p.Renderer.sharedMaterial = material;
            }

            p.Renderer.sortingLayerID = sortingLayerId;
            p.Renderer.sortingOrder = sortingOrder;
            p.Position = position;
            p.Velocity = velocity;
            p.Shape = shape;
            p.Colour = colour;
            p.Gravity = gravity;
            p.Age = 0f;
            p.Life = life;
            p.StartSize = startSize;
            p.EndSize = endSize;
            p.FloorY = floorY;
            p.Splash = splash;
            p.AlignToVelocity = alignToVelocity;
            p.Steady = steady;

            p.Transform.gameObject.SetActive(true);
            Draw(p);
            live.Add(p);
        }

        private Particle MakeParticle()
        {
            GameObject go = new GameObject("Particle");
            go.transform.SetParent(transform, false);

            Particle p = new Particle();
            p.Transform = go.transform;
            p.Renderer = go.AddComponent<SpriteRenderer>();
            return p;
        }

        private void Update()
        {
            float dt = Time.deltaTime;

            for (int i = live.Count - 1; i >= 0; i--)
            {
                Particle p = live[i];
                p.Age += dt;
                p.Velocity.y -= p.Gravity * dt;
                p.Position += p.Velocity * dt;

                bool landed = p.Position.y <= p.FloorY;
                if (p.Age >= p.Life || landed)
                {
                    if (landed && p.Splash)
                    {
                        SplashAt(new Vector2(p.Position.x, p.FloorY), p.Colour);
                    }

                    Retire(i);
                    continue;
                }

                Draw(p);
            }

            if (destroyWhenEmpty && live.Count == 0)
            {
                Destroy(gameObject);
            }
        }

        private void SplashAt(Vector2 point, Color colour)
        {
            Color c = colour;
            c.a *= 0.8f;
            Emit(CloudFx.SoftDot, point + Vector2.up * 0.04f, new Vector2(-0.9f, 1.4f), 0.22f, 0.09f, 0.03f, c,
                 Vector2.one, 9f, float.NegativeInfinity, false, false);
            Emit(CloudFx.SoftDot, point + Vector2.up * 0.04f, new Vector2(0.9f, 1.6f), 0.22f, 0.09f, 0.03f, c,
                 Vector2.one, 9f, float.NegativeInfinity, false, false);
        }

        private void Retire(int index)
        {
            Particle p = live[index];
            p.Transform.gameObject.SetActive(false);
            spare.Push(p);

            int last = live.Count - 1;
            live[index] = live[last];
            live.RemoveAt(last);
        }

        private static void Draw(Particle p)
        {
            float t = p.Life > 0f ? p.Age / p.Life : 1f;
            float size = Mathf.Lerp(p.StartSize, p.EndSize, t);

            // quick fade in, long fade out, so nothing pops on or off
            float fade = p.Steady ? 1f : Mathf.Clamp01(Mathf.Min(t / 0.12f, (1f - t) / 0.45f));

            p.Transform.position = new Vector3(p.Position.x, p.Position.y, 0f);
            p.Transform.localScale = new Vector3(size * p.Shape.x, size * p.Shape.y, 1f);

            if (p.AlignToVelocity && p.Velocity.sqrMagnitude > 0.0001f)
            {
                float angle = Mathf.Atan2(p.Velocity.y, p.Velocity.x) * Mathf.Rad2Deg + 90f;
                p.Transform.rotation = Quaternion.Euler(0f, 0f, angle);
            }
            else
            {
                p.Transform.rotation = Quaternion.identity;
            }

            Color c = p.Colour;
            c.a *= fade;
            p.Renderer.color = c;
        }
    }
}
