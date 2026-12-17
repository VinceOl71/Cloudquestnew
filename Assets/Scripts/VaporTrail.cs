using System.Collections.Generic;
using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// Water vapor rising off warm water (Level 3-1). While the sun shines,
    /// dots of vapor rise from a strip of water and drift over to a cloud
    /// spot, where they gather into a cloud on their own: evaporation, then
    /// condensation.
    /// </summary>
    public class VaporTrail : MonoBehaviour
    {
        [Tooltip("The sun that heats the water. Vapor only rises while it shines.")]
        [SerializeField] private Sun sun;

        [Tooltip("The checklist to tick Evaporation and Condensation on.")]
        [SerializeField] private WaterCycleTracker tracker;

        [Tooltip("Width of the strip of water the vapor rises from, centred on this object.")]
        [SerializeField] private float sourceWidth = 4f;

        [Tooltip("Where the vapor gathers into a cloud.")]
        [SerializeField] private CloudSpot target;

        [Tooltip("Makes the cloud when the vapor has gathered.")]
        [SerializeField] private CloudController clouds;

        [Tooltip("The cloud the vapor forms.")]
        [SerializeField] private CloudType forms = CloudType.Cumulus;

        [Tooltip("Seconds each bit of vapor takes to rise.")]
        [SerializeField] private float riseSeconds = 2.5f;

        [Tooltip("Seconds each bit of vapor takes to drift over to the cloud spot.")]
        [SerializeField] private float driftSeconds = 3.5f;

        [Tooltip("Bits of vapor per second.")]
        [SerializeField] private float perSecond = 7f;

        private struct Dot
        {
            public SpriteRenderer Renderer;
            public Vector2 From;
            public float Born;
        }

        private static readonly Color VaporColour = new Color(1f, 1f, 1f, 0.7f);

        private readonly List<Dot> dots = new List<Dot>();
        private readonly Stack<SpriteRenderer> spare = new Stack<SpriteRenderer>();
        private float firstAt = -1f;
        private float budget;
        private bool condensed;

        private float Life { get { return riseSeconds + driftSeconds; } }

        private void Update()
        {
            bool shining = sun == null || sun.Shining;
            if (shining)
            {
                Emit();
            }

            if (firstAt >= 0f && !condensed && Time.time - firstAt >= Life)
            {
                Condense();
            }

            Animate();
        }

        private void Emit()
        {
            if (firstAt < 0f)
            {
                firstAt = Time.time;
                if (tracker != null)
                {
                    tracker.Tick(WaterCycleStage.Evaporation);
                }
            }

            budget += Time.deltaTime * perSecond;
            while (budget >= 1f)
            {
                budget -= 1f;
                Dot dot = new Dot();
                dot.Renderer = Take();
                dot.From = (Vector2)transform.position + Vector2.right * Random.Range(-sourceWidth * 0.5f, sourceWidth * 0.5f);
                dot.Born = Time.time;
                dots.Add(dot);
            }
        }

        private void Condense()
        {
            condensed = true;
            if (clouds != null && target != null && target.IsEmpty)
            {
                clouds.Place(target, forms, true);
            }
            if (tracker != null)
            {
                tracker.Tick(WaterCycleStage.Condensation);
            }
        }

        private void Animate()
        {
            Vector2 to = target != null ? (Vector2)target.transform.position : (Vector2)transform.position + Vector2.up * 4f;
            for (int i = dots.Count - 1; i >= 0; i--)
            {
                Dot dot = dots[i];
                float age = Time.time - dot.Born;
                if (age >= Life)
                {
                    Give(dot.Renderer);
                    dots.RemoveAt(i);
                    continue;
                }

                // straight up to the cloud's height, then across to it
                float up = CloudFx.InOutSine(Mathf.Clamp01(age / riseSeconds));
                float across = CloudFx.InOutSine(Mathf.Clamp01((age - riseSeconds) / driftSeconds));
                float wobble = Mathf.Sin(age * 3f + dot.From.x * 5f) * 0.15f * (1f - across);
                Vector2 at = new Vector2(Mathf.Lerp(dot.From.x, to.x, across) + wobble, Mathf.Lerp(dot.From.y, to.y, up));
                dot.Renderer.transform.position = at;

                float fade = Mathf.Min(Mathf.Clamp01(age / 0.4f), Mathf.Clamp01((Life - age) / 0.6f));
                Color c = VaporColour;
                c.a *= fade;
                dot.Renderer.color = c;
                float size = Mathf.Lerp(0.18f, 0.32f, age / Life);
                dot.Renderer.transform.localScale = Vector3.one * size;
            }
        }

        private SpriteRenderer Take()
        {
            if (spare.Count > 0)
            {
                SpriteRenderer reused = spare.Pop();
                reused.enabled = true;
                return reused;
            }
            GameObject go = new GameObject("Vapor");
            go.transform.SetParent(transform, true);
            SpriteRenderer r = go.AddComponent<SpriteRenderer>();
            r.sprite = CloudFx.SoftDot;
            r.sortingOrder = 5;
            return r;
        }

        private void Give(SpriteRenderer r)
        {
            r.enabled = false;
            spare.Push(r);
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = new Color(0.6f, 0.85f, 1f, 0.8f);
            Vector3 half = Vector3.right * sourceWidth * 0.5f;
            Gizmos.DrawLine(transform.position - half, transform.position + half);
            if (target != null)
            {
                Gizmos.DrawLine(transform.position, target.transform.position);
            }
        }
    }
}
