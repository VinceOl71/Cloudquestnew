using UnityEngine;
using UnityEngine.InputSystem;

namespace CloudQuest
{
    /// <summary>
    /// A green patch on loose soil where the learner can plant a tree by
    /// clicking it (Level 2-2). Once every spot on the soil has a tree, the
    /// roots hold the soil and heavy rain no longer washes it away.
    /// </summary>
    public class PlantingSpot : MonoBehaviour
    {
        [Tooltip("Size of the clickable area, centred on the spot.")]
        [SerializeField] private Vector2 area = new Vector2(1f, 1.4f);

        [Tooltip("The green marker that shows where a tree can go. Fades once planted.")]
        [SerializeField] private SpriteRenderer marker;

        [Tooltip("The tree that grows when the spot is clicked. Starts hidden.")]
        [SerializeField] private SpriteRenderer tree;

        [Tooltip("The loose soil this spot sits on. If it washes away, the spot goes with it.")]
        [SerializeField] private LooseSoil ground;

        [Tooltip("Camera that turns the mouse into a world point. Falls back to the main camera.")]
        [SerializeField] private Camera view;

        private const float GrowSeconds = 0.5f;

        private Vector3 treeScale = Vector3.one;
        private Vector3 treePosition;
        private float treeHeight;
        private Color markerColour = Color.white;
        private float plantedAt = -1f;

        public bool Planted { get; private set; }

        private void Awake()
        {
            if (tree != null)
            {
                treeScale = tree.transform.localScale;
                treePosition = tree.transform.position;
                treeHeight = tree.bounds.size.y;
                tree.enabled = false;
            }
            if (marker != null)
            {
                markerColour = marker.color;
            }
        }

        private void Update()
        {
            bool gone = ground != null && ground.HasWashedAway;
            if (gone)
            {
                Planted = false;
                plantedAt = -1f;
                Show(false, false);
                return;
            }

            if (!Planted)
            {
                Show(true, false);
                if (Clicked())
                {
                    Plant();
                }
                return;
            }

            float t = Mathf.Clamp01((Time.time - plantedAt) / GrowSeconds);
            GrowTree(CloudFx.OutBack(t));
            if (marker != null)
            {
                Color c = markerColour;
                c.a = markerColour.a * (1f - t);
                marker.color = c;
            }
        }

        private void Plant()
        {
            Planted = true;
            plantedAt = Time.time;
            if (tree != null)
            {
                tree.enabled = true;
                GrowTree(0f);
            }
        }

        private void Show(bool showMarker, bool showTree)
        {
            if (marker != null)
            {
                marker.enabled = showMarker;
                marker.color = markerColour;
            }
            if (tree != null)
            {
                tree.enabled = showTree;
            }
        }

        /// <summary>Scales the tree up from its roots, so it grows out of the ground.</summary>
        private void GrowTree(float k)
        {
            if (tree == null)
            {
                return;
            }
            tree.transform.localScale = new Vector3(treeScale.x * Mathf.Max(0.05f, k), treeScale.y * k, treeScale.z);
            tree.transform.position = treePosition + Vector3.down * (treeHeight * (1f - k) * 0.5f);
        }

        private bool Clicked()
        {
            Mouse mouse = Mouse.current;
            if (mouse == null || !mouse.leftButton.wasPressedThisFrame)
            {
                return false;
            }

            Camera cam = view != null ? view : Camera.main;
            if (cam == null)
            {
                return false;
            }

            Vector2 screen = mouse.position.ReadValue();
            Vector3 world = cam.ScreenToWorldPoint(new Vector3(screen.x, screen.y, -cam.transform.position.z));
            Vector2 centre = transform.position;
            return Mathf.Abs(world.x - centre.x) <= area.x * 0.5f && Mathf.Abs(world.y - centre.y) <= area.y * 0.5f;
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = new Color(0.3f, 0.9f, 0.3f, 0.6f);
            Gizmos.DrawWireCube(transform.position, area);
        }
    }
}
