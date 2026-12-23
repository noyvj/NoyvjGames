"""Friends and their visits, turn-based: a repaired robot joins the queue; on your next repair (or tune-up) everyone queued comes to the door and
waits there, never missed, until you let them in. When every robot is fixed there is no next repair to wait for, so they all come at once.
Nothing depends on real time."""

import gifts
import robots


def on_repair(shop, robot_id):
    """A Test Rig run passed: whoever was waiting comes to the door; the one just mended (if new to the queue) joins it."""
    arrivals = [i for i in shop.queue if i != robot_id]
    shop.door = [i for i in robots.ORDER if i in set(shop.door) | set(arrivals)]
    shop.queue = [i for i in shop.queue if i == robot_id]
    if robot_id not in shop.gifts and robot_id not in shop.door and robot_id not in shop.queue:
        shop.queue.append(robot_id)
    flush_if_done(shop)
    return arrivals


def flush_if_done(shop):
    if len(shop.fixed) == len(robots.ALL_ROBOTS) and shop.queue:
        shop.door = [i for i in robots.ORDER if i in set(shop.door) | set(shop.queue)]
        shop.queue = []


def collect(shop, robot_id):
    """Let a visitor in: their gift is yours. False when nobody by that name is at the door."""
    if robot_id not in shop.door:
        return False
    shop.door.remove(robot_id)
    shop.gifts.add(robot_id)
    return True


def has_tool(shop, tool):
    return gifts.tool_robot(tool) in shop.gifts


def tidy(shop):
    """After a load: every fixed robot is exactly one of queued, at the door or gifted (so no gift can ever be lost)."""
    shop.gifts &= shop.fixed
    shop.door = [i for i in robots.ORDER if i in set(shop.door) and i in shop.fixed and i not in shop.gifts]
    shop.queue = [i for i in shop.queue if i in shop.fixed and i not in shop.gifts and i not in shop.door]
    shop.queue += [i for i in robots.ORDER if i in shop.fixed and i not in shop.gifts and i not in shop.door and i not in shop.queue]
    flush_if_done(shop)
