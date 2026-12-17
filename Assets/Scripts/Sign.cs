using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// A place name and a message. The name (for example "PLAINS") floats
    /// above the sign; the message shows in the hint line when the player
    /// walks into the sign's area. A sign can also open a gate, which is how
    /// the plateau in Level 1-2 lets the player on once they have landed.
    /// </summary>
    public class Sign : MonoBehaviour
    {
        [Tooltip("Caption drawn above the sign in the world, for example PLAINS. Leave empty for none.")]
        [SerializeField] private string label = "";

        [Tooltip("Said in the hint line when the player walks in.")]
        [TextArea]
        [SerializeField] private string message = "";

        [Tooltip("Size of the area, centred on the sign, that counts as reaching it.")]
        [SerializeField] private Vector2 area = new Vector2(2f, 3f);

        [Tooltip("Seconds the message stays on screen.")]
        [SerializeField] private float seconds = 5f;

        [Tooltip("Only count the player once they are standing in the area, not jumping through it.")]
        [SerializeField] private bool onlyWhenGrounded;

        [Tooltip("Optional gate that opens the first time the player reaches the sign.")]
        [SerializeField] private Gate opens;

        [Tooltip("Height of the caption above the sign, in world units.")]
        [SerializeField] private float labelHeight = 1.6f;

        private bool inside;
        private GUIStyle captionStyle;

        /// <summary>True once the player has reached the sign at least once.</summary>
        public bool Reached { get; private set; }

        private void FixedUpdate()
        {
            bool now = PlayerInside();
            if (now && !inside)
            {
                Enter();
            }
            inside = now;
        }

        private void Enter()
        {
            Reached = true;
            if (!string.IsNullOrEmpty(message))
            {
                LevelMessages.Say(message, Time.time, seconds);
            }
            if (opens != null && !opens.IsOpen)
            {
                opens.Open();
            }
        }

        private bool PlayerInside()
        {
            Collider2D[] hits = Physics2D.OverlapBoxAll(transform.position, area, 0f);
            for (int i = 0; i < hits.Length; i++)
            {
                PlayerMovement player = hits[i].GetComponent<PlayerMovement>();
                if (player != null && (!onlyWhenGrounded || player.Grounded))
                {
                    return true;
                }
            }
            return false;
        }

        private void OnGUI()
        {
            if (string.IsNullOrEmpty(label))
            {
                return;
            }

            Camera view = Camera.main;
            if (view == null)
            {
                return;
            }

            Vector3 screen = view.WorldToScreenPoint(transform.position + Vector3.up * labelHeight);
            if (screen.z < 0f)
            {
                return;
            }

            if (captionStyle == null)
            {
                captionStyle = new GUIStyle(GUI.skin.label);
                captionStyle.alignment = TextAnchor.MiddleCenter;
                captionStyle.fontStyle = FontStyle.Bold;
                captionStyle.fontSize = 18;
            }

            // As wide as the text, so a long label is not cut off
            float width = Mathf.Max(240f, captionStyle.CalcSize(new GUIContent(label)).x + 24f);
            Rect box = new Rect(screen.x - width * 0.5f, Screen.height - screen.y - 14f, width, 28f);
            Color old = GUI.color;
            GUI.color = new Color(0f, 0f, 0f, 0.6f);
            GUI.Label(new Rect(box.x + 1.5f, box.y + 1.5f, box.width, box.height), label, captionStyle);
            GUI.color = Color.white;
            GUI.Label(box, label, captionStyle);
            GUI.color = old;
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = new Color(1f, 0.85f, 0.2f, 0.6f);
            Gizmos.DrawWireCube(transform.position, area);
        }
    }
}
