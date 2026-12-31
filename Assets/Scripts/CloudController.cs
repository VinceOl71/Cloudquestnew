using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace CloudQuest
{
    /// <summary>
    /// The learner's side of the cloud mechanic. Keys 1 to 5 pick a cloud;
    /// left-clicking a glowing spot forms it there, left-clicking a cloud
    /// changes it into the picked one, and right-clicking a cloud removes it.
    /// Each spot holds one cloud and there is no other limit.
    ///
    /// Every rule it enforces comes from CloudScience and CloudCurriculum, and
    /// every refusal says which rule it was, so a wrong click still teaches.
    /// </summary>
    public class CloudController : MonoBehaviour
    {
        [Tooltip("Prefab used for a cloud. Needs a Cloud component.")]
        [SerializeField] private Cloud cloudPrefab;

        [Tooltip("Which level this is, and so which clouds are unlocked and whether rain falls. Leave empty to allow every cloud, with rain.")]
        [SerializeField] private LevelProgress progress;

        [Tooltip("Camera that turns the mouse into a world point. Falls back to the main camera.")]
        [SerializeField] private Camera view;

        [Tooltip("Seconds a message about a refused click stays on screen.")]
        [SerializeField] private float messageSeconds = 3f;

        private readonly List<Cloud> clouds = new List<Cloud>();

        // Shows the learner's clouds as the warrior's bending. Null when the
        // level has no player; clouds then simply pop into place.
        private CloudBender bender;

        /// <summary>Raised whenever a cloud is formed, changed or removed, for puzzles and UI.</summary>
        public System.Action CloudsChanged;

        /// <summary>The cloud the number keys have picked.</summary>
        public CloudType Selected { get; private set; }

        /// <summary>The latest hint for the learner, or empty. Shared with every level piece through LevelMessages.</summary>
        public string Message
        {
            get { return LevelMessages.Current(Time.time); }
        }

        private void Start()
        {
            IList<CloudType> unlocked = UnlockedClouds();
            Selected = unlocked.Count > 0 ? unlocked[0] : CloudType.Cumulus;

            bender = CloudBender.JoinPlayer();

            // Let the spots glow with the same material the clouds are drawn with
            Material material = cloudPrefab != null ? cloudPrefab.ArtMaterial : null;
            for (int i = 0; i < CloudSpot.All.Count; i++)
            {
                CloudSpot.All[i].UseMaterial(material);
            }

            // Clouds already in the sky when the level opens, such as the one
            // blocking the sun in World 3, are there before the first frame
            for (int i = 0; i < CloudSpot.All.Count; i++)
            {
                CloudSpot spot = CloudSpot.All[i];
                if (spot.StartsWithCloud)
                {
                    Place(spot, spot.StartingCloud, false);
                }
            }
        }

        private void Update()
        {
            ReadKeys();
            ReadMouse();
        }

        private void ReadKeys()
        {
            Keyboard keyboard = Keyboard.current;
            if (keyboard == null)
            {
                return;
            }

            if (keyboard.digit1Key.wasPressedThisFrame || keyboard.numpad1Key.wasPressedThisFrame) Pick(1);
            if (keyboard.digit2Key.wasPressedThisFrame || keyboard.numpad2Key.wasPressedThisFrame) Pick(2);
            if (keyboard.digit3Key.wasPressedThisFrame || keyboard.numpad3Key.wasPressedThisFrame) Pick(3);
            if (keyboard.digit4Key.wasPressedThisFrame || keyboard.numpad4Key.wasPressedThisFrame) Pick(4);
            if (keyboard.digit5Key.wasPressedThisFrame || keyboard.numpad5Key.wasPressedThisFrame) Pick(5);
        }

        private void ReadMouse()
        {
            Mouse mouse = Mouse.current;
            Vector2 point;
            bool onScreen = TryMouseWorld(mouse, out point);
            CloudSpot spot = onScreen ? SpotAt(point) : null;

            for (int i = 0; i < CloudSpot.All.Count; i++)
            {
                CloudSpot.All[i].Hovered = CloudSpot.All[i] == spot;
            }

            if (spot == null)
            {
                return;
            }

            if (mouse.leftButton.wasPressedThisFrame)
            {
                if (spot.Occupant == null)
                {
                    TryForm(spot, Selected);
                }
                else
                {
                    TryChange(spot.Occupant, Selected);
                }
            }
            else if (mouse.rightButton.wasPressedThisFrame && spot.Occupant != null)
            {
                TryRemove(spot.Occupant);
            }
        }

        /// <summary>Picks the cloud on a number key, if it has been unlocked.</summary>
        public bool Pick(int key)
        {
            CloudType type = CloudScience.ForKey(key);
            if (!IsUnlocked(type))
            {
                Say(CloudScience.DisplayName(type) + " unlocks in level " + CloudCurriculum.UnlocksIn(type) + ".");
                return false;
            }

            Selected = type;
            Say(string.Empty);
            return true;
        }

        /// <summary>Forms a cloud on an empty spot.</summary>
        public bool TryForm(CloudSpot spot, CloudType type)
        {
            if (cloudPrefab == null || spot == null || spot.Occupant != null)
            {
                return false;
            }

            if (!IsUnlocked(type))
            {
                spot.Reject();
                Say(CloudScience.DisplayName(type) + " unlocks in level " + CloudCurriculum.UnlocksIn(type) + ".");
                return false;
            }

            if (!CloudScience.CanFormAt(type, spot.Kind))
            {
                spot.Reject();
                Say(CloudScience.WhyNot(type, spot.Kind, false, type));
                return false;
            }

            Cloud cloud = Place(spot, type, true, bender != null ? Bending.CloudWaits : 0f);
            Bend(Bending.MoveFor(type), cloud, type);
            return cloud != null;
        }

        /// <summary>
        /// Forms a cloud for the level rather than for the learner: one the
        /// level opens with, or one made by the level itself, such as water
        /// vapour rising and condensing in World 3. The learner's unlocks do
        /// not apply, since the learner did not choose it. Returns null if
        /// the spot is already taken.
        /// </summary>
        public Cloud Place(CloudSpot spot, CloudType type, bool animate)
        {
            return Place(spot, type, animate, 0f);
        }

        private Cloud Place(CloudSpot spot, CloudType type, bool animate, float waitForMist)
        {
            if (cloudPrefab == null || spot == null || spot.Occupant != null)
            {
                return null;
            }

            Cloud cloud = Instantiate(cloudPrefab, spot.transform.position, Quaternion.identity);
            cloud.Form(type, spot, RainFalls, animate, waitForMist);
            spot.Occupant = cloud;
            clouds.Add(cloud);

            Changed();
            return cloud;
        }

        /// <summary>Changes the cloud on a spot into another type.</summary>
        public bool TryChange(Cloud cloud, CloudType type)
        {
            if (cloud == null || cloud.IsLeaving || cloud.Spot == null)
            {
                return false;
            }

            if (cloud.Busy)
            {
                // still finishing the last change; a click now would be lost in it
                cloud.Reject();
                return false;
            }

            if (!IsUnlocked(type))
            {
                cloud.Reject();
                Say(CloudScience.DisplayName(type) + " unlocks in level " + CloudCurriculum.UnlocksIn(type) + ".");
                return false;
            }

            if (!CloudScience.CanChange(cloud.Type, type, cloud.Spot.Kind))
            {
                cloud.Reject();
                Say(CloudScience.WhyNot(type, cloud.Spot.Kind, true, cloud.Type));
                return false;
            }

            // winding a storm down happens around the tower that is there now
            CloudType from = cloud.Type;
            cloud.ChangeTo(type);
            Bend(Bending.MoveForChange(from, type), cloud, from == CloudType.Cumulonimbus ? from : type);
            Changed();
            return true;
        }

        /// <summary>Removes a cloud, freeing its spot straight away.</summary>
        public bool TryRemove(Cloud cloud)
        {
            if (cloud == null || cloud.IsLeaving)
            {
                return false;
            }

            if (cloud.Spot != null && cloud.Spot.Occupant == cloud)
            {
                cloud.Spot.Occupant = null;
            }

            clouds.Remove(cloud);
            Bend(BendingMove.Release, cloud, cloud.Type);
            cloud.Dissolve();

            Changed();
            return true;
        }

        /// <summary>The unlocked clouds, in number key order. Drives the HUD.</summary>
        public IList<CloudType> UnlockedClouds()
        {
            if (progress != null)
            {
                return CloudCurriculum.AvailableAt(progress.Stage);
            }

            List<CloudType> every = new List<CloudType>();
            for (int key = 1; key <= CloudScience.KeyCount; key++)
            {
                every.Add(CloudScience.ForKey(key));
            }

            return every;
        }

        /// <summary>Clouds currently in the level, for a puzzle to inspect.</summary>
        public IList<Cloud> ActiveClouds()
        {
            for (int i = clouds.Count - 1; i >= 0; i--)
            {
                if (clouds[i] == null)
                {
                    clouds.RemoveAt(i);   // destroyed elsewhere
                }
            }

            return clouds;
        }

        /// <summary>With no LevelProgress assigned, every cloud is allowed.</summary>
        public bool IsUnlocked(CloudType type)
        {
            return progress == null || progress.Allows(type);
        }

        private bool RainFalls
        {
            get { return progress == null || progress.RainFalls; }
        }

        private void Say(string text)
        {
            LevelMessages.Say(text, Time.time, messageSeconds);
        }

        /// <summary>The warrior's part in what just happened. Only for clouds the learner made, changed or removed.</summary>
        private void Bend(BendingMove move, Cloud cloud, CloudType shape)
        {
            if (bender != null && cloud != null)
            {
                bender.Perform(move, cloud.FinishedShape(shape), cloud.DrawOrder);
            }
        }

        private void Changed()
        {
            if (CloudsChanged != null)
            {
                CloudsChanged();
            }
        }

        private bool TryMouseWorld(Mouse mouse, out Vector2 point)
        {
            point = Vector2.zero;
            Camera cam = view != null ? view : Camera.main;
            if (mouse == null || cam == null)
            {
                return false;
            }

            Vector2 screen = mouse.position.ReadValue();
            if (screen.x < 0f || screen.y < 0f || screen.x > Screen.width || screen.y > Screen.height)
            {
                return false;
            }

            Vector3 world = cam.ScreenToWorldPoint(new Vector3(screen.x, screen.y, -cam.transform.position.z));
            point = world;
            return true;
        }

        /// <summary>The spot under a point. Where spots overlap, the nearest centre wins.</summary>
        private static CloudSpot SpotAt(Vector2 point)
        {
            CloudSpot best = null;
            float bestDistance = float.MaxValue;

            for (int i = 0; i < CloudSpot.All.Count; i++)
            {
                CloudSpot spot = CloudSpot.All[i];
                if (!spot.Contains(point))
                {
                    continue;
                }

                float distance = ((Vector2)spot.transform.position - point).sqrMagnitude;
                if (distance < bestDistance)
                {
                    bestDistance = distance;
                    best = spot;
                }
            }

            return best;
        }
    }
}
