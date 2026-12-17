using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// The sun in Level 3-1. A cloud on the blocker spot hides it; once the
    /// learner removes that cloud, the sun shines and starts heating the
    /// water below it.
    /// </summary>
    public class Sun : MonoBehaviour
    {
        [Tooltip("The cloud spot in front of the sun. The sun shines once it is empty.")]
        [SerializeField] private CloudSpot blocker;

        [Tooltip("The sun's art.")]
        [SerializeField] private SpriteRenderer art;

        [Tooltip("Brightness while a cloud is in front, 0 to 1.")]
        [SerializeField] private float dimmed = 0.45f;

        [Tooltip("Said once when the sun comes out. Leave empty to say nothing.")]
        [TextArea]
        [SerializeField] private string shineMessage = "";

        private const int RayCount = 8;
        private static readonly Color RayColour = new Color(1f, 0.9f, 0.45f, 1f);

        private Color artColour = Color.white;
        private SpriteRenderer glow;
        private SpriteRenderer[] rays;
        private float shoneAt;

        /// <summary>True once the cloud in front has gone.</summary>
        public bool Shining { get; private set; }

        private void Awake()
        {
            if (art == null)
            {
                art = GetComponent<SpriteRenderer>();
            }
            if (art != null)
            {
                artColour = art.color;
            }
            MakeRays();
            ShowRays(0f);
        }

        // Update, not Start: the level's starting cloud is only placed in
        // CloudController.Start, and every Start runs before the first Update.
        private void Update()
        {
            if (!Shining && (blocker == null || blocker.IsEmpty))
            {
                Shining = true;
                shoneAt = Time.time;
                if (!string.IsNullOrEmpty(shineMessage))
                {
                    LevelMessages.Say(shineMessage, Time.time);
                }
            }

            float light = Shining ? Mathf.Clamp01((Time.time - shoneAt) / 0.6f) : 0f;
            if (art != null)
            {
                float k = Mathf.Lerp(dimmed, 1f, light);
                art.color = new Color(artColour.r * k, artColour.g * k, artColour.b * k, artColour.a);
            }
            ShowRays(light);
        }

        private void MakeRays()
        {
            int order = art != null ? art.sortingOrder : 0;
            int layer = art != null ? art.sortingLayerID : 0;

            glow = NewDot("Glow", layer, order - 1);
            rays = new SpriteRenderer[RayCount];
            for (int i = 0; i < RayCount; i++)
            {
                rays[i] = NewDot("Ray " + i, layer, order - 1);
            }
        }

        private SpriteRenderer NewDot(string name, int layer, int order)
        {
            GameObject go = new GameObject(name);
            go.transform.SetParent(transform, false);
            SpriteRenderer dot = go.AddComponent<SpriteRenderer>();
            dot.sprite = CloudFx.SoftDot;
            dot.sortingLayerID = layer;
            dot.sortingOrder = order;
            return dot;
        }

        private void ShowRays(float light)
        {
            float size = art != null ? art.bounds.size.x : 1f;
            float pulse = 1f + 0.08f * Mathf.Sin(Time.time * 3f);

            Color glowColour = RayColour;
            glowColour.a = 0.45f * light;
            glow.color = glowColour;
            glow.transform.position = transform.position;
            SetWorldSize(glow.transform, size * 2.4f * pulse);

            float spin = Time.time * 12f;
            for (int i = 0; i < RayCount; i++)
            {
                float angle = (spin + i * 360f / RayCount) * Mathf.Deg2Rad;
                float reach = size * (0.95f + 0.12f * Mathf.Sin(Time.time * 4f + i));
                rays[i].transform.position = transform.position + new Vector3(Mathf.Cos(angle), Mathf.Sin(angle), 0f) * reach;
                Color c = RayColour;
                c.a = 0.8f * light;
                rays[i].color = c;
                SetWorldSize(rays[i].transform, size * 0.35f * pulse);
            }
        }

        private static void SetWorldSize(Transform t, float size)
        {
            Vector3 parent = t.parent != null ? t.parent.lossyScale : Vector3.one;
            float unit = CloudFx.SoftDot != null ? CloudFx.SoftDot.bounds.size.x : 1f;
            float s = size / Mathf.Max(0.0001f, unit);
            t.localScale = new Vector3(s / Mathf.Max(0.0001f, parent.x), s / Mathf.Max(0.0001f, parent.y), 1f);
        }
    }
}
