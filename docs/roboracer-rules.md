# 2026 IFAC Roborace Rules

## Vehicle Class

Vehicle Class only allows vehicles that meet the following constraints:

a. Vehicles must be built according to ROBORACER guidelines, but alternative parts may be allowed as long as they comply with regulations. Unclear or ambiguous items must be confirmed in advance with race organizers.
b. Each vehicle is inspected as part of qualifying to determine if it meets criteria. If criteria are not met, the vehicle cannot participate.
c. The ROBORACER competition is an algorithm competition. Hardware that confers an advantage is not permitted.
d. Chassis: The race is designed for 1:10 Traxxas chassis (e.g., TRA74054, TRA6804R). While these chassis are recommended, chassis generally within 15% of Traxxas vehicle dimensions are allowed (238mm <= width <= 341mm, 454mm <= length <= 654mm). Both 4WD and 2WD are allowed.
e. Tires: No restriction (both sponge and rubber are permitted). However, chemical additives are strictly prohibited.
f. Main computing unit: No restriction on specifications. Only one computing unit may be used.
g. LiDAR: No restriction on specifications. Only one LiDAR sensor may be used. 3D LiDAR is also permitted.
h. Camera: Both a single camera (e.g., Logitech C270, Logitech C920, Raspberry Pi Camera Module V2, Arducam) and a stereo camera (e.g., Intel Realsense, ZED) are permitted. Cameras that provide additional information via onboard processing, such as detection or VIO results, are not permitted. (Depth information is allowed.)
i. Motor: No restriction on specifications. Only a single motor may be used for the powertrain.
j. Battery: 4S LiPo battery or 3S or lower. There is no limit on the number of batteries, as long as the total cell count does not exceed 4S (e.g., 2S + 2S is allowed).
k. Detection box: The vehicle must be easily detected by the opponent’s LiDAR. Therefore, the vehicle must occupy a space of at least 12 x 12 cm in any horizontal plane between 10 and 30 cm above the ground.
l. Foam bumper: The bumper must be soft to minimize damage. If two or more vehicles are on the track, these two components (Detection box and foam bumper) must be attached.
m. Other sensors: Other sensors (IMU, encoders, custom electronic speed controllers) are allowed. Indoor GPS sensors (e.g., Marvelmind) are not allowed.

## Track and Race Environment

The competition will be held at BEXCO in Busan. The characteristics of the environment in which the track will be constructed are as follows:

The floor of BEXCO Exhibition Center 2, 3rd Floor, Hall 5A, where the track will be installed, is hardened concrete with a urethane coating finish. This surface is characterized by a significantly lower friction coefficient compared to typical asphalt pavement and is notably smooth.

The track dimensions are approximately 8 m × 22 m.

## Random Static Obstacles

- A total of three static obstacles are randomly placed.
- Each participating team and the referees place one static obstacle each.
- Each obstacle is smaller than 0.5m x 0.5m.
- Obstacle locations are placed after both vehicles have completed preparations at the start lines.
- After obstacles are placed, only the start signal may be transmitted to the vehicles.
- Obstacles are removed during the race.
- Obstacles are removed safely when neither vehicle is affected.

## Summary

- vehicle width: 238mm <= width <= 341mm
- vehicle length: 454mm <= length <= 654mm
- detection box: 12 x 12 cm in any horizontal plane between 10 and 30 cm above the ground
- track dimensions: 8 m × 22 m
- obstacles: 3 static obstacles, each smaller than 0.5m x 0.5m

additional constraints specified by us:
- wall thickness of air duct: `uniform(μ=0.25m, r=0.025m)`
- minimal drivable track width: `1.5m`
- length of centerline: `uniform(min=60m, max=90m)`
