using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// Once the player walks through it, a fall puts them back here instead
    /// of at the start of the level.
    /// </summary>
    public class Checkpoint : MonoBehaviour
    {
        [Tooltip("Size of the area, centred on the checkpoint, that the player walks through.")]
        [SerializeField] private Vector2 area = new Vector2(1f, 3f);

        public bool Reached { get; private set; }

        private void FixedUpdate()
        {
            if (Reached)
            {
                return;
            }

            Collider2D[] hits = Physics2D.OverlapBoxAll(transform.position, area, 0f);
            for (int i = 0; i < hits.Length; i++)
            {
                PlayerRespawn player = hits[i].GetComponent<PlayerRespawn>();
                if (player != null)
                {
                    player.SetSpawn(transform);
                    Reached = true;
                    return;
                }
            }
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = new Color(0.3f, 0.9f, 0.4f, 0.6f);
            Gizmos.DrawWireCube(transform.position, area);
        }
    }
}
