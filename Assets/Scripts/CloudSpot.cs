using System.Collections.Generic;
using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// A glowing place in the level where a cloud can form. White spots are
    /// low in the sky and blue spots are high. Each spot holds one cloud; the
    /// learner clicks it to form, change or remove that cloud.
    ///
    /// The glow is drawn from a generated sprite, so the Cloud Spot prefab
    /// is just an empty GameObject with this component: drag it into a
    /// level and set its kind and width. Tick "starts with cloud" for a
    /// spot the level opens with a cloud already on.
    /// </summary>
    public class CloudSpot : MonoBehaviour
    {
        private static readonly List<CloudSpot> all = new List<CloudSpot>();

        /// <summary>Every spot in the loaded level.</summary>
        public static IList<CloudSpot> All { get { return all; } }

        [Tooltip("Low spots are white and take cumulus, stratus and nimbus. High spots are blue and take only cirrus.")]
        [SerializeField] private SpotKind kind = SpotKind.Low;

        [Tooltip("Width of the spot in world units. A stratus stretches across all of it.")]
        [SerializeField] private float width = 2.6f;

        [Tooltip("Height of the clickable area, in world units.")]
        [SerializeField] private float height = 1.6f;

        [Header("Starting cloud")]
        [Tooltip("Tick to have a cloud already on this spot when the level opens, for the learner to change or remove (World 3).")]
        [SerializeField] private bool startsWithCloud;

        [Tooltip("The cloud already on this spot when the level opens. It need not be unlocked yet, since the learner did not choose it.")]
        [SerializeField] private CloudType startingCloud = CloudType.Cumulus;

        [Header("Glow")]
        [SerializeField] private Color lowColour = new Color(1f, 1f, 1f, 0.7f);
        [SerializeField] private Color highColour = new Color(0.45f, 0.75f, 1f, 0.85f);

        [Tooltip("Sorting order of the glow. Clouds draw at 5, so the glow sits just behind them.")]
        [SerializeField] private int sortingOrder = 4;

        [Tooltip("Seconds for one pulse of the glow.")]
        [SerializeField] private float pulseSeconds = 1.6f;

        private SpriteRenderer halo;
        private SpriteRenderer core;
        private SpriteParticles motes;
        private float seed;
        private float shown = 1f;
        private float hover;
        private float rejectUntil = -10f;
        private float moteBudget;

        public SpotKind Kind { get { return kind; } }

        public float Width { get { return width; } }

        /// <summary>Whether the level opens with a cloud already on this spot.</summary>
        public bool StartsWithCloud { get { return startsWithCloud; } }

        /// <summary>The cloud the level opens with on this spot, when it has one.</summary>
        public CloudType StartingCloud { get { return startingCloud; } }

        /// <summary>The cloud on this spot, or null when it is empty.</summary>
        public Cloud Occupant { get; set; }

        public bool IsEmpty { get { return Occupant == null; } }

        /// <summary>Set each frame by the cloud controller while the mouse is over the spot.</summary>
        public bool Hovered { get; set; }

        private Color Colour { get { return kind == SpotKind.High ? highColour : lowColour; } }

        private void OnEnable()
        {
            if (!all.Contains(this))
            {
                all.Add(this);
            }
        }

        private void OnDisable()
        {
            all.Remove(this);
        }

        private void Awake()
        {
            seed = Random.value * 10f;
            halo = MakeGlow("Glow Halo", sortingOrder);
            core = MakeGlow("Glow Core", sortingOrder);
            motes = SpriteParticles.Create("Glow Motes", transform, halo, 0);
        }

        /// <summary>Draws the glow with the same material as the clouds.</summary>
        public void UseMaterial(Material material)
        {
            if (material == null)
            {
                return;
            }

            halo.sharedMaterial = material;
            core.sharedMaterial = material;
            motes.UseMaterial(material);
        }

        /// <summary>Whether a world point is on this spot or on the cloud sitting on it.</summary>
        public bool Contains(Vector2 point)
        {
            if (Area().Contains(point))
            {
                return true;
            }

            if (Occupant != null)
            {
                Bounds b = Occupant.ArtBounds;
                return point.x >= b.min.x && point.x <= b.max.x && point.y >= b.min.y && point.y <= b.max.y;
            }

            return false;
        }

        /// <summary>A shake and a red flash: this cloud cannot form here.</summary>
        public void Reject()
        {
            rejectUntil = Time.time + 0.35f;
        }

        private Rect Area()
        {
            Vector2 p = transform.position;
            return new Rect(p.x - width * 0.5f, p.y - height * 0.5f, width, height);
        }

        private SpriteRenderer MakeGlow(string name, int order)
        {
            GameObject child = new GameObject(name);
            child.transform.SetParent(transform, false);
            SpriteRenderer glow = child.AddComponent<SpriteRenderer>();
            glow.sprite = CloudFx.SoftDot;
            glow.sortingOrder = order;
            return glow;
        }

        private void Update()
        {
            float now = Time.time;
            float dt = Time.deltaTime;
            float t = now + seed;

            // Fade right down once a cloud covers the spot, but stay just
            // visible so the learner can see where the spot was
            float wantShown = Occupant == null ? 1f : 0.15f;
            shown = Mathf.MoveTowards(shown, wantShown, dt * 3f);
            hover = Mathf.MoveTowards(hover, Hovered ? 1f : 0f, dt * 8f);

            float pulse = 0.5f + 0.5f * Mathf.Sin(t * Mathf.PI * 2f / pulseSeconds);
            float grow = 1f + 0.05f * pulse + 0.08f * hover;

            Vector3 shake = Vector3.zero;
            Color colour = Colour;
            if (now < rejectUntil)
            {
                float left = (rejectUntil - now) / 0.35f;
                shake.x = Mathf.Sin(now * 70f) * 0.1f * left;
                colour = Color.Lerp(colour, new Color(1f, 0.35f, 0.3f, colour.a), left);
            }

            halo.transform.localPosition = shake;
            halo.transform.localScale = new Vector3(width * 1.15f * grow, height * 0.9f * grow, 1f);
            Color haloColour = colour;
            haloColour.a = colour.a * shown * (0.35f + 0.3f * pulse + 0.3f * hover);
            halo.color = haloColour;

            core.transform.localPosition = shake;
            core.transform.localScale = new Vector3(width * 0.55f * grow, height * 0.35f * grow, 1f);
            Color coreColour = Color.Lerp(colour, Color.white, 0.5f);
            coreColour.a = colour.a * shown * (0.45f + 0.35f * pulse + 0.2f * hover);
            core.color = coreColour;

            // Sparkles drift up off an empty spot, so it reads as "something can happen here"
            if (Occupant == null)
            {
                moteBudget += dt * 3f;
                while (moteBudget >= 1f)
                {
                    moteBudget -= 1f;
                    Vector2 at = (Vector2)transform.position
                               + new Vector2(Random.Range(-0.45f, 0.45f) * width, Random.Range(-0.25f, 0.1f) * height);
                    Color mote = Color.Lerp(Colour, Color.white, 0.6f);
                    mote.a = 0.8f;
                    motes.Puff(at, new Vector2(0f, Random.Range(0.25f, 0.5f)), Random.Range(0.9f, 1.4f), 0.12f, 0.04f, mote);
                }
            }
        }

        private void OnValidate()
        {
            width = Mathf.Max(0.5f, width);
            height = Mathf.Max(0.5f, height);

            // A cumulonimbus grows out of a cumulus, so it sits where a cumulus can
            CloudType formsAs = startingCloud == CloudType.Cumulonimbus ? CloudType.Cumulus : startingCloud;
            if (startsWithCloud && !CloudScience.CanFormAt(formsAs, kind))
            {
                Debug.LogWarning(name + ": a " + CloudScience.DisplayName(startingCloud) + " cannot form on a "
                                 + (kind == SpotKind.High ? "blue (high)" : "white (low)") + " spot.", this);
            }
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = kind == SpotKind.High ? new Color(0.45f, 0.75f, 1f) : Color.white;
            Gizmos.DrawWireCube(transform.position, new Vector3(width, height, 0f));

            if (startsWithCloud)
            {
                // a filled middle marks a spot that opens with a cloud on it
                Color fill = Gizmos.color;
                fill.a = 0.35f;
                Gizmos.color = fill;
                Gizmos.DrawCube(transform.position, new Vector3(width * 0.8f, height * 0.5f, 0f));
            }
        }
    }
}
