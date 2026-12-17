using System.Collections;
using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// A barrier that something else opens: a sign the player reached, a
    /// checklist that finished. Opening switches the collider off at once
    /// and sinks the art into the ground.
    /// </summary>
    public class Gate : MonoBehaviour
    {
        [Tooltip("The collider that blocks the way while the gate is shut.")]
        [SerializeField] private Collider2D barrier;

        [Tooltip("What the gate looks like. Sinks out of sight when it opens.")]
        [SerializeField] private SpriteRenderer art;

        [Tooltip("Seconds the art takes to sink.")]
        [SerializeField] private float sinkSeconds = 0.6f;

        public bool IsOpen { get; private set; }

        public void Open()
        {
            if (IsOpen)
            {
                return;
            }

            IsOpen = true;
            if (barrier != null)
            {
                barrier.enabled = false;
            }
            if (art != null)
            {
                StartCoroutine(Sink());
            }
        }

        private IEnumerator Sink()
        {
            Transform moving = art.transform;
            Vector3 from = moving.position;
            Vector3 to = from + Vector3.down * art.bounds.size.y;
            float t = 0f;
            while (t < 1f)
            {
                t = Mathf.Min(1f, t + Time.deltaTime / Mathf.Max(0.01f, sinkSeconds));
                moving.position = Vector3.Lerp(from, to, t * t);
                yield return null;
            }
            art.enabled = false;
        }
    }
}
