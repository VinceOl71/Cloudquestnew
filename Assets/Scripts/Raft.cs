using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// A raft that floats on a lake and rises with it (Level 3-2). The player
    /// stands on it while rain fills the lake, and is lifted up to a ledge
    /// they could not jump to from the empty lake.
    /// </summary>
    [RequireComponent(typeof(Rigidbody2D))]
    public class Raft : MonoBehaviour
    {
        [Tooltip("The water the raft floats on.")]
        [SerializeField] private WaterBody water;

        [Tooltip("How far the bottom of the raft sits below the surface, in world units.")]
        [SerializeField] private float floatOffset = 0.1f;

        [Tooltip("Height of the gentle bob on the water, in world units.")]
        [SerializeField] private float bob = 0.04f;

        private Rigidbody2D body;
        private float bottomOffset;

        private void Awake()
        {
            body = GetComponent<Rigidbody2D>();
            body.bodyType = RigidbodyType2D.Kinematic;
            body.interpolation = RigidbodyInterpolation2D.Interpolate;

            // how far the raft's origin sits above its own bottom edge
            Collider2D solid = GetComponent<Collider2D>();
            Renderer art = GetComponentInChildren<Renderer>();
            float bottom = solid != null ? solid.bounds.min.y : art != null ? art.bounds.min.y : transform.position.y;
            bottomOffset = transform.position.y - bottom;
        }

        private void FixedUpdate()
        {
            if (water == null)
            {
                return;
            }

            float y = water.SurfaceY - floatOffset + bottomOffset + Mathf.Sin(Time.time * 2f) * bob;
            body.MovePosition(new Vector2(body.position.x, y));
        }
    }
}
