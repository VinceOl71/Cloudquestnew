using UnityEngine;
using UnityEngine.Tilemaps;

namespace CloudQuest
{
    /// <summary>
    /// Builds the terrain's merged collider when the level loads. The levels
    /// are written by Tools/LevelBuilder outside the editor, so the composite
    /// collider has no stored outline until it is generated once; without
    /// this the player could fall through the ground on the first frame.
    /// </summary>
    [RequireComponent(typeof(CompositeCollider2D))]
    public class TerrainColliders : MonoBehaviour
    {
        private void Awake()
        {
            TilemapCollider2D tiles = GetComponent<TilemapCollider2D>();
            if (tiles != null)
            {
                tiles.ProcessTilemapChanges();
            }
            GetComponent<CompositeCollider2D>().GenerateGeometry();
        }
    }
}
