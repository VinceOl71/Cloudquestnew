using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// A hole in the path that the worn-down rock fills (Level 2-1). Once the
    /// rock has eroded, its pieces fly over in an arc, the hole fills with
    /// soil and a sprout pops up: weathering, then erosion, then soil
    /// formation, which is the order the run-through teaches.
    /// </summary>
    public class SoilHole : MonoBehaviour
    {
        [Tooltip("The rock whose pieces fill this hole.")]
        [SerializeField] private ErodibleRock source;

        [Tooltip("Collider that becomes solid ground once the hole is filled. Starts switched off.")]
        [SerializeField] private Collider2D fill;

        [Tooltip("The soil that grows up out of the hole.")]
        [SerializeField] private SpriteRenderer soil;

        [Tooltip("A sprout that pops up on the new soil.")]
        [SerializeField] private SpriteRenderer sprout;

        [TextArea]
        [SerializeField] private string erosionMessage = "Erosion: rainwater carries the pieces away.";

        [TextArea]
        [SerializeField] private string formationMessage = "Soil formation.";

        [Tooltip("Seconds the pieces take to travel from the rock to the hole.")]
        [SerializeField] private float travelSeconds = 1.6f;

        [Tooltip("Colour of the pieces that travel.")]
        [SerializeField] private Color gritColour = new Color(0.55f, 0.52f, 0.5f, 1f);

        private const float Gravity = 9f;
        private const float GrowSeconds = 0.6f;
        private const float SproutSeconds = 0.4f;

        private SpriteParticles grit;
        private Vector3 soilScale = Vector3.one;
        private Vector3 soilPosition;
        private float soilHeight;
        private Vector3 sproutScale = Vector3.one;
        private float erodedAt = -1f;
        private float filledAt = -1f;
        private float gritBudget;

        public bool Filled { get; private set; }

        private void Awake()
        {
            if (fill != null)
            {
                fill.enabled = false;
            }
            if (soil != null)
            {
                soilScale = soil.transform.localScale;
                soilPosition = soil.transform.position;
                soilHeight = soil.bounds.size.y;
                soil.enabled = false;
            }
            if (sprout != null)
            {
                sproutScale = sprout.transform.localScale;
                sprout.enabled = false;
            }
            Renderer like = soil != null ? (Renderer)soil : GetComponentInChildren<Renderer>();
            if (like != null)
            {
                grit = SpriteParticles.Create("Travelling grit", transform, like, 2);
            }
        }

        private void Update()
        {
            if (source == null)
            {
                return;
            }

            if (erodedAt < 0f)
            {
                if (source.HasEroded)
                {
                    erodedAt = Time.time;
                    LevelMessages.Say(erosionMessage, Time.time);
                }
                return;
            }

            float travelled = Time.time - erodedAt;
            if (travelled < travelSeconds)
            {
                SendGrit();
                return;
            }

            if (!Filled)
            {
                Fill();
            }

            float since = Time.time - filledAt;
            if (since <= GrowSeconds + SproutSeconds + 0.1f)
            {
                Grow(since);
            }
        }

        /// <summary>Throws pieces from the rock so they land in the hole.</summary>
        private void SendGrit()
        {
            if (grit == null)
            {
                return;
            }

            Vector2 from = source.transform.position;
            Vector2 to = transform.position;
            gritBudget += Time.deltaTime * 30f;
            while (gritBudget >= 1f)
            {
                gritBudget -= 1f;
                float flight = Random.Range(0.7f, 1.1f);
                Vector2 start = from + new Vector2(Random.Range(-0.4f, 0.4f), Random.Range(-0.2f, 0.3f));
                Vector2 end = to + new Vector2(Random.Range(-0.4f, 0.4f), 0f);
                Vector2 velocity = new Vector2((end.x - start.x) / flight,
                                               (end.y - start.y + 0.5f * Gravity * flight * flight) / flight);
                grit.Debris(start, velocity, flight, Random.Range(0.08f, 0.14f), gritColour, Gravity);
            }
        }

        private void Fill()
        {
            Filled = true;
            filledAt = Time.time;
            if (fill != null)
            {
                fill.enabled = true;
            }
            if (soil != null)
            {
                soil.enabled = true;
            }
            LevelMessages.Say(formationMessage, Time.time);
        }

        private void Grow(float since)
        {
            float t = Mathf.Clamp01(since / GrowSeconds);
            if (soil != null)
            {
                // grows up from the bottom of the hole
                float k = CloudFx.OutCubic(t);
                soil.transform.localScale = new Vector3(soilScale.x, soilScale.y * k, soilScale.z);
                soil.transform.position = soilPosition + Vector3.down * (soilHeight * (1f - k) * 0.5f);
            }
            if (sprout != null)
            {
                float s = Mathf.Clamp01((since - GrowSeconds) / SproutSeconds);
                sprout.enabled = s > 0f;
                sprout.transform.localScale = sproutScale * CloudFx.OutBack(s);
            }
        }
    }
}
