using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// A heap of loose soil that heavy rain washes away. It slumps, darkens
    /// with water and runs off in muddy drips as the rain lands, then gives
    /// way and clears the path. Like rock, it ignores drizzle; unlike rock it
    /// goes quickly, because loose soil has nothing holding it together.
    /// </summary>
    [RequireComponent(typeof(SpriteRenderer))]
    public class LooseSoil : MonoBehaviour, IRainTarget
    {
        [Tooltip("Rainfall that has to land on the soil before it washes away.")]
        [SerializeField] private float rainToWashAway = 1.2f;

        [Tooltip("How far the soil slumps down while the rain soaks it, in world units.")]
        [SerializeField] private float slump = 0.5f;

        [Tooltip("Seconds the last of the soil takes to wash away once it gives way.")]
        [SerializeField] private float washSeconds = 0.6f;

        [Tooltip("Colour of the mud that runs off.")]
        [SerializeField] private Color mudColour = new Color(0.42f, 0.3f, 0.2f, 1f);

        private SpriteRenderer spriteRenderer;
        private Collider2D solid;
        private SpriteParticles mud;
        private Vector3 startPosition;
        private Color startColour;
        private float absorbed;
        private float lastRainAt = -10f;
        private float washStart = -1f;
        private float mudBudget;

        /// <summary>0 to 1, for a progress indicator or a puzzle to read.</summary>
        public float Progress
        {
            get { return rainToWashAway <= 0f ? 1f : Mathf.Clamp01(absorbed / rainToWashAway); }
        }

        public bool HasWashedAway { get; private set; }

        private void Awake()
        {
            spriteRenderer = GetComponent<SpriteRenderer>();
            solid = GetComponent<Collider2D>();
            startPosition = transform.position;
            startColour = spriteRenderer.color;
            mud = SpriteParticles.Create("Mud", transform, spriteRenderer, 1);
        }

        public void ReceiveRain(CloudType cloud, float amount, bool erosive)
        {
            if (!erosive || HasWashedAway)
            {
                return;
            }

            lastRainAt = Time.time;
            absorbed += amount;

            if (absorbed >= rainToWashAway)
            {
                HasWashedAway = true;
                washStart = Time.time;

                // gone from under the player's feet straight away; the art follows
                if (solid != null)
                {
                    solid.enabled = false;
                }
            }
        }

        private void Update()
        {
            if (!spriteRenderer.enabled)
            {
                return;
            }

            float p = Progress;
            Bounds b = spriteRenderer.bounds;

            if (HasWashedAway)
            {
                // The rest slides down and thins out in a rush of mud
                float t = Mathf.Clamp01((Time.time - washStart) / washSeconds);
                transform.position = startPosition + Vector3.down * (slump + 0.6f * CloudFx.OutCubic(t));
                Color c = Color.Lerp(startColour, mudColour, 0.5f);
                c.a = startColour.a * (1f - t);
                spriteRenderer.color = c;
                EmitMud(b, 40f);

                if (t >= 1f)
                {
                    spriteRenderer.enabled = false;
                    mud.ReleaseWhenDone();
                }

                return;
            }

            // Slumps and darkens as it soaks
            transform.position = startPosition + Vector3.down * (slump * p);
            spriteRenderer.color = Color.Lerp(startColour, Color.Lerp(startColour, mudColour, 0.5f), p);

            if (Time.time - lastRainAt < 0.2f)
            {
                EmitMud(b, 14f);
            }
        }

        private void EmitMud(Bounds b, float perSecond)
        {
            mudBudget += Time.deltaTime * perSecond;
            while (mudBudget >= 1f)
            {
                mudBudget -= 1f;
                Vector2 at = new Vector2(Random.Range(b.min.x, b.max.x), Random.Range(b.center.y, b.max.y));
                Vector2 velocity = new Vector2(Random.Range(-0.8f, 0.8f), Random.Range(-0.5f, 0.5f));
                mud.Debris(at, velocity, Random.Range(0.4f, 0.8f), Random.Range(0.07f, 0.13f), mudColour, 9f);
            }
        }
    }
}
