using UnityEngine;
using UnityEngine.Serialization;

namespace CloudQuest
{
    /// <summary>
    /// A rock that only heavy rain wears down. It sinks from the top as the
    /// rain lands, shedding grit, so the learner can watch it go and can jump
    /// over it once it is low enough. Drizzle wets it but carries nothing
    /// away, so the learner has to make the cloud that will.
    /// </summary>
    [RequireComponent(typeof(SpriteRenderer))]
    public class ErodibleRock : MonoBehaviour, IRainTarget
    {
        [Tooltip("Rainfall that has to land on this rock before it is worn away completely.")]
        [SerializeField] private float rainToErode = 3f;

        [Tooltip("Lower the rock from the top as it wears, so progress is visible and the wall gets easier to jump over.")]
        [FormerlySerializedAs("fadeWhileEroding")]
        [SerializeField] private bool wearDownWhileEroding = true;

        [Tooltip("Colour of the grit that breaks off.")]
        [SerializeField] private Color gritColour = new Color(0.55f, 0.52f, 0.5f, 1f);

        [Tooltip("Said once, when heavy rain first starts to wear the rock. Leave empty to say nothing.")]
        [TextArea]
        [SerializeField] private string weatheringMessage = "";

        [Tooltip("Said when light rain lands on the rock and does nothing, at most every few seconds.")]
        [TextArea]
        [SerializeField] private string drizzleMessage = "Too light to wear down the rock. Try heavier rain.";

        [Tooltip("Put the rock back whole when the player respawns, so a level whose other pieces reset (2-2's loose soil) cannot be passed with the rock already gone.")]
        [SerializeField] private bool resetWhenPlayerRespawns;

        private const float DrizzleMessageGap = 3f;
        private float drizzleSaidAt = -100f;

        private SpriteRenderer spriteRenderer;
        private Collider2D solid;
        private BoxCollider2D box;
        private SpriteParticles grit;

        private Vector3 startPosition;
        private Vector3 startScale;
        private Vector2 startSize;
        private Vector2 startBoxSize;
        private float fullHeight;
        private Color startColour;

        private float absorbed;
        private float lastRainAt = -10f;
        private float wetness;
        private float gritBudget;

        /// <summary>0 to 1, for a progress indicator or a puzzle to read.</summary>
        public float Progress
        {
            get { return rainToErode <= 0f ? 1f : Mathf.Clamp01(absorbed / rainToErode); }
        }

        public bool HasEroded { get; private set; }

        /// <summary>True once heavy rain has started to wear the rock.</summary>
        public bool StartedWearing { get; private set; }

        private bool Tiled { get { return spriteRenderer.drawMode != SpriteDrawMode.Simple; } }

        private void Awake()
        {
            spriteRenderer = GetComponent<SpriteRenderer>();
            solid = GetComponent<Collider2D>();
            box = solid as BoxCollider2D;

            startPosition = transform.position;
            startScale = transform.localScale;
            startSize = spriteRenderer.size;
            startBoxSize = box != null ? box.size : Vector2.zero;
            startColour = spriteRenderer.color;
            fullHeight = spriteRenderer.bounds.size.y;

            grit = SpriteParticles.Create("Grit", transform, spriteRenderer, 1);
        }

        private void OnEnable()
        {
            if (resetWhenPlayerRespawns)
            {
                PlayerRespawn.Respawned += ResetRock;
            }
        }

        private void OnDisable()
        {
            PlayerRespawn.Respawned -= ResetRock;
        }

        /// <summary>Puts the rock back whole, as it was when the level started.</summary>
        public void ResetRock()
        {
            HasEroded = false;
            absorbed = 0f;
            wetness = 0f;
            lastRainAt = -10f;
            gritBudget = 0f;
            transform.position = startPosition;
            transform.localScale = startScale;
            if (Tiled)
            {
                spriteRenderer.size = startSize;
            }
            if (box != null && Tiled)
            {
                box.size = startBoxSize;
            }
            spriteRenderer.color = startColour;
            spriteRenderer.enabled = true;
            if (solid != null)
            {
                solid.enabled = true;
            }
        }

        public void ReceiveRain(CloudType cloud, float amount, bool erosive)
        {
            lastRainAt = Time.time;

            if (HasEroded)
            {
                return;
            }

            // Light rain wets the rock but carries nothing away
            if (!erosive)
            {
                if (!string.IsNullOrEmpty(drizzleMessage) && Time.time - drizzleSaidAt >= DrizzleMessageGap)
                {
                    drizzleSaidAt = Time.time;
                    LevelMessages.Say(drizzleMessage, Time.time);
                }
                return;
            }

            if (!StartedWearing)
            {
                StartedWearing = true;
                if (!string.IsNullOrEmpty(weatheringMessage))
                {
                    LevelMessages.Say(weatheringMessage, Time.time, 6f);
                }
            }

            absorbed += amount;

            if (wearDownWhileEroding)
            {
                WearTo(1f - Progress);
            }

            if (absorbed >= rainToErode)
            {
                Erode();
            }
        }

        private void Update()
        {
            if (HasEroded)
            {
                return;
            }

            // Darkens while wet and dries off again afterwards
            bool raining = Time.time - lastRainAt < 0.2f;
            wetness = Mathf.MoveTowards(wetness, raining ? 1f : 0f, Time.deltaTime * (raining ? 3f : 0.5f));
            spriteRenderer.color = Color.Lerp(startColour, startColour * new Color(0.72f, 0.74f, 0.8f, 1f), wetness);

            // Only heavy rain actually wears it, and that is when grit breaks off
            if (raining && absorbed > 0f)
            {
                gritBudget += Time.deltaTime * 18f;
                Bounds b = spriteRenderer.bounds;
                while (gritBudget >= 1f)
                {
                    gritBudget -= 1f;
                    Vector2 at = new Vector2(Random.Range(b.min.x, b.max.x), b.max.y - Random.Range(0f, 0.15f));
                    Vector2 velocity = new Vector2(Random.Range(-1.4f, 1.4f), Random.Range(0.6f, 2f));
                    grit.Debris(at, velocity, Random.Range(0.5f, 0.9f), Random.Range(0.06f, 0.12f), gritColour, 12f);
                }
            }
        }

        /// <summary>Lowers the rock to a share of its height, keeping its base where it was.</summary>
        private void WearTo(float share)
        {
            share = Mathf.Clamp01(share);

            if (Tiled)
            {
                spriteRenderer.size = new Vector2(startSize.x, startSize.y * share);
            }
            else
            {
                transform.localScale = new Vector3(startScale.x, startScale.y * share, startScale.z);
            }

            if (box != null && Tiled)
            {
                box.size = new Vector2(startBoxSize.x, startBoxSize.y * share);
            }

            // keep the bottom on the ground while the top comes down
            float lost = fullHeight * (1f - share);
            transform.position = startPosition + Vector3.down * (lost * 0.5f);
        }

        private void Erode()
        {
            HasEroded = true;

            // A last shower of grit as the remains give way
            Bounds b = spriteRenderer.bounds;
            for (int i = 0; i < 16; i++)
            {
                Vector2 at = new Vector2(Random.Range(b.min.x, b.max.x), Random.Range(b.min.y, b.max.y + 0.2f));
                Vector2 velocity = new Vector2(Random.Range(-2f, 2f), Random.Range(1f, 3f));
                grit.Debris(at, velocity, Random.Range(0.5f, 1f), Random.Range(0.08f, 0.16f), gritColour, 12f);
            }

            // Kept when the rock can come back, so it can break again
            if (!resetWhenPlayerRespawns)
            {
                grit.ReleaseWhenDone();
            }
            spriteRenderer.enabled = false;

            if (solid != null)
            {
                solid.enabled = false;
            }
        }
    }
}
